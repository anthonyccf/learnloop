"""Deterministic practice against the two authored questions in the assignment snapshot."""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from learnloop.core.errors import ServiceError
from learnloop.core.grounding import grounding_fingerprint
from learnloop.core.schemas import Assessment, GroundingReview, PlanChoice, WorkbenchDecision, WorkbenchTutorReply
from learnloop.persistence.database import Chunk, Course
from learnloop.services.clients import Services

# Fingerprints cover the full authored question, rubric, key and cited seed passage.
SAMPLE_QUESTIONS = {
    "588871c9ac564943276fdb115b4e259e9f7b8e104292fffd0a6605cea71a4dad",
    "45b14b8b91a05cdaf9f2ab365823c78a7625661dd70a842b9a056d8b2b432c88",
}


class AssignmentServices(Services):
    supports_slide_images = False
    last_resolved_model = "authored-sample"
    last_generation_usage = {"inputTokens": 0, "outputTokens": 0, "costUsd": 0}

    def search(self, query, owner_id, course_id, document_ids, limit):
        terms = set(re.findall(r"\w+", query.casefold()))
        with Session(self.vectors.engine) as db:
            rows = db.execute(
                select(Chunk.id, Chunk.text).join(Course, Course.id == Chunk.course_id)
                .where(Course.owner_id == owner_id, Course.id == course_id, Chunk.document_id.in_(document_ids))
                .order_by(Chunk.ordinal, Chunk.id)
            ).all()
        scored = [(len(terms.intersection(re.findall(r"\w+", row.text.casefold()))), row.id) for row in rows]
        return [key for score, key in sorted(scored, key=lambda item: -item[0]) if score][:limit]

    def generate(self, role, instruction, context, output, **options):
        if output is WorkbenchDecision:
            previous = context.get("previousActivity") or {}
            action = "quiz" if previous.get("kind") == "lesson" else "lesson"
            return output(action=action, reason="The sample pairs a short lesson with a practice question.")
        if output is PlanChoice:
            return output(candidateId=context["candidates"][0]["id"], rationale="Practice the highest-ranked eligible objective.")
        if output is GroundingReview:
            chunks = {row["chunkId"]: row for row in context["passages"]}
            known = grounding_fingerprint(context["item"], chunks) in SAMPLE_QUESTIONS
            return output(status="supported" if known else "unsupported", summary="Checked against the authored sample bank.")
        if output is Assessment and context.get("selectedChoiceId") in ("a", "b", "c", "d"):
            choice = context["selectedChoiceId"]
            return output(feedback="Correct choice." if context["correct"] else "Review the worked example and try again.",
                          uncertain=False, coverage=[{
                              "criterionId": row["id"], "score": row["choiceScores"][choice],
                              "reason": "Scored using the sample question's saved rubric.",
                              "responseQuote": "",
                          } for row in context["rubric"]])
        if output is WorkbenchTutorReply:
            return output(text="From the sample lesson: " + context["lesson"]["takeaway"], nextAction="none")
        raise ServiceError("live_model_required", "This activity requires live model services. See the README for setup.", False)


def configured_services(settings):
    return AssignmentServices(settings) if settings.assignment_demo else Services(settings)
