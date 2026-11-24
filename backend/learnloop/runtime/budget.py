"""Enforce prospective model spending limits for live workflows and chat."""

from datetime import timedelta
from decimal import Decimal
from time import sleep

from sqlalchemy import select

from learnloop.persistence.database import ModelBudget, ModelBudgetCall, Run, StudySession, now, uid

NANOS_PER_DOLLAR = 10**9
SESSION = "learning_session"
PREPARATION = "preparation_run"


class ModelBudgetExhausted(Exception):
    code = "model_budget_exhausted"

    def __init__(self, scope):
        setting = "LEARNING_SESSION_BUDGET_USD" if scope == SESSION else "PREPARATION_RUN_BUDGET_USD"
        super().__init__(f"The model spending cap was reached. Raise {setting} and restart the API and worker to continue.")


def budget_key(run):
    if run.snapshot["workflow"] == "course_preparation":
        return PREPARATION, run.id
    if session_id := run.input.get("session_id"):
        return SESSION, session_id
    return None


def limit_nanos(settings, scope):
    limit = settings.learning_session_budget_usd if scope == SESSION else settings.preparation_run_budget_usd
    return int(limit * NANOS_PER_DOLLAR)


def budget_projection(settings, scope, entry):
    limit = limit_nanos(settings, scope)
    spent = entry.spent_nanos if entry else 0
    return {
        "limitUsd": limit / NANOS_PER_DOLLAR,
        "spentUsd": spent / NANOS_PER_DOLLAR,
        "remainingUsd": max(0, limit - spent) / NANOS_PER_DOLLAR,
        "status": "reached" if spent >= limit else "warning" if spent * 5 >= limit * 4 else "available",
    }


def budget_status(db, settings, key):
    return budget_projection(settings, key[0], db.get(ModelBudget, key))


def require_budget(db, settings, key):
    if key and budget_status(db, settings, key)["status"] == "reached":
        raise ModelBudgetExhausted(key[0])


class BudgetedServices:
    def __init__(self, services, factory, key, settings, *, stop_check=None):
        self._services = services
        self._factory = factory
        self._key = key
        self.settings = settings
        self._limit = limit_nanos(settings, key[0])
        self._stop_check = stop_check

    def __getattr__(self, name):
        return getattr(self._services, name)

    def _locked_budget(self, db):
        scope, scope_id = self._key
        query = select(ModelBudget).where(ModelBudget.scope == scope, ModelBudget.scope_id == scope_id).with_for_update()
        entry = db.scalar(query)
        if entry is None:
            # Lock the existing parent so concurrent callers can initialize once.
            parent = StudySession if scope == SESSION else Run
            db.get(parent, scope_id, with_for_update=True)
            entry = db.scalar(query)
            if entry is None:
                entry = ModelBudget(scope=scope, scope_id=scope_id, spent_nanos=0)
                db.add(entry)
        return entry

    def _acquire(self):
        call_id = uid()
        while True:
            if self._stop_check:
                self._stop_check()
            with self._factory.begin() as db:
                entry = self._locked_budget(db)
                if entry.spent_nanos >= self._limit:
                    raise ModelBudgetExhausted(self._key[0])
                current_time = now()
                if not entry.active_call_id or entry.lease_until <= current_time:
                    entry.active_call_id = call_id
                    # A crashed process must not block a session permanently.
                    entry.lease_until = current_time + timedelta(minutes=15)
                    return call_id
            sleep(0.2)

    def _invoke(self, call, *args, **kwargs):
        call_id = self._acquire()
        dispatched = False
        try:
            if self._stop_check:
                self._stop_check()
            dispatched = True
            return call(*args, **kwargs)
        finally:
            usage = getattr(self._services, "last_generation_usage", None) if dispatched else None
            cost = (usage or {}).get("costUsd")
            nanos = round(Decimal(str(cost)) * NANOS_PER_DOLLAR) if cost is not None else 0
            with self._factory.begin() as db:
                entry = self._locked_budget(db)
                if dispatched:
                    db.add(ModelBudgetCall(id=call_id, scope_id=self._key[1], cost_nanos=nanos, cost_reported=cost is not None))
                    entry.spent_nanos += nanos
                if entry.active_call_id == call_id:
                    entry.active_call_id = None
                    entry.lease_until = None

    def generate(self, *args, **kwargs):
        return self._invoke(self._services.generate, *args, **kwargs)

    def verify(self, *args, **kwargs):
        verifier = getattr(self._services, "verify", None)
        if verifier is None:
            return self.generate("Expert", *args, **kwargs)
        return self._invoke(verifier, *args, **kwargs)
