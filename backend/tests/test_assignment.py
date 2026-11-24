"""Exercise the assignment seed, worker and assessment with no external providers."""
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from learnloop.api import create_app
from learnloop.core.config import Settings
from learnloop.worker import work_once


@pytest.mark.parametrize(("answer", "expected"), [("b", True), ("a", False)])
def test_sample_lesson_to_saved_assessment(tmp_path, answer, expected):
    root = Path(__file__).resolve().parents[2]
    database = tmp_path / "practice.db"
    shutil.copyfile(root / "database/sample.sqlite3", database)
    settings = Settings(
        _env_file=None, database_url="sqlite:///" + database.as_posix(),
        assignment_demo=True, api_token="test-only", local_owner_id="local-owner",
    )
    app = create_app(settings)
    try:
        with TestClient(app, headers={"Authorization": "Bearer test-only"}) as client:
            assert client.get("/health/ready").status_code == 200
            course = client.get("/api/courses").json()[0]
            base = f"/api/workbench/courses/{course['id']}/memories"
            memory = client.get(base).json()[0]
            path = f"/api/workbench/memories/{memory['id']}"
            lesson = client.get(path).json()
            assert lesson["lesson"]["sources"]
            request = {"mode": "auto", "continuation": True, "stepId": lesson["stepId"]}
            assert client.post(path + "/start", json=request).status_code == 202
            assert work_once(app.state.factory, app.state.services)
            quiz = client.get(path).json()
            assert len(quiz["activity"]["choices"]) == 4
            assert "correctChoiceId" not in quiz["activity"]
            response = {"operationId": "sample-answer", "expectedLearnerVersion": quiz["version"], "choiceId": answer}
            assert client.post(path + "/answer", json=response).status_code == 202
            assert work_once(app.state.factory, app.state.services)
            result = client.get(path).json()
            assert result["assessment"]["correct"] is expected
            assert result["assessment"]["rubricScore"] == int(expected)
            assert len(result["history"]) == 1
    finally:
        app.state.factory.kw["bind"].dispose()
        app.state.services.vectors.engine.dispose()
