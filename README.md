# LearnLoop

LearnLoop turns course notes into lessons and practice questions. The Expert prepares source-linked material, the Tutor selects an activity, and the Assessing agent records feedback and evidence of learning.

This course submission includes the Next.js learner interface and workbench, the FastAPI backend and job worker, and a populated SQLite database. The **Gradient Descent Lab** sample has a source document, a published lesson, a worked example, a flashcard, two multiple-choice questions and a saved session ready to use.

## Run locally

Install **Python 3.12** and **Node.js 20.9 or later** with npm. From the repository root, run the following commands. First-time setup needs internet access to install dependencies and build the frontend.

```shell
python setup_local.py
python run.py
```

Open [LearnLoop](http://127.0.0.1:3110/learn). Keep the terminal open while using the app. Ctrl+C stops the frontend, API and worker. On a system where Python 3.12 is named `python3.12`, use that command in both steps.

## Try the sample

1. Open **Learn** and use **Sample session** in **Gradient Descent Lab**. Read *Gradient descent, one small step*. Open the lesson's source to inspect the original note.
2. Select **Continue**. The worker assigns a practice question. Choose an answer and select **Submit answer**.
3. Read the rubric feedback and refresh the page. The answer, assessment and session history persist in SQLite. Use **+ New session** for a fresh attempt.

Assignment mode uses the authored question bank and scores each choice against its stored rubric. Activity selection follows the Tutor's eligibility rules, the sample chat returns a lesson reminder, and passage search matches words in the notes. These steps run locally without an API key.

## Project layout

| Path | Purpose |
| --- | --- |
| `frontend/src/app`, `frontend/src/components` | Learner pages, workbench and server-side API proxy |
| `backend/learnloop/agents` | Expert, Tutoring and Assessing implementations |
| `backend/learnloop/api`, `backend/learnloop/runtime` | FastAPI routes, job dispatch and durable worker |
| `backend/learnloop/services/assignment.py` | Local sample responses and rubric scoring |
| `backend/migrations` | Versioned SQLite schema |
| `database/sample.sqlite3` | Committed starter database, including the authored questions |
| `backend/data/learnloop.db` | Writable copy created by setup, excluded from Git |

Setup generates a local token in `backend/.env`. The launcher passes it to the frontend server automatically. Setup preserves existing configuration and progress. To start another fresh demo, set `DATABASE_URL` to a new SQLite filename in the same data directory and rerun setup.

## Live model workflows

To prepare new uploads or use generative tutoring and assessment, stop LearnLoop and edit `backend/.env`. Set `ASSIGNMENT_DEMO=false`, set `DATABASE_URL=sqlite:///data/live.db` for a fresh live workspace, and supply an `OPENROUTER_API_KEY` and an `OPENROUTER_MODEL` your account can use. Start Ollama at the configured `OLLAMA_BASE_URL` and install the embedding model with `ollama pull bge-m3`.

Run setup and the launcher again. In **Materials**, create a course and upload a short text file or text-based PDF. The worker prepares the course with Ollama embeddings and OpenRouter model calls. OpenRouter usage can incur charges. The separate research evaluation bundles and historical experiment outputs are outside this submission.

## Verification

While LearnLoop is running, [API liveness](http://127.0.0.1:8110/health/live) should return `{"status":"ok","service":"learnloop-api"}`. The [API documentation](http://127.0.0.1:8110/docs) includes the authenticated readiness check. Use the generated backend token with Swagger's **Authorize** button.

After setup, run `npm test` from `frontend` for the frontend suite. From `backend`, run `.venv\Scripts\python -m pytest -q` on Windows or `.venv/bin/python -m pytest -q` on macOS/Linux. The backend smoke tests use temporary copies of the starter database and exercise both correct and incorrect answers.
