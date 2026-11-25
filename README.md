# LearnLoop

LearnLoop is a course-grounded learning application. The Expert agent prepares lessons and questions from course materials, the Tutor selects learning activities, and the Assessing agent provides feedback and records evidence of understanding.

This submission includes the Next.js frontend, FastAPI backend, background worker, and a populated SQLite database. The database contains four courses and five uploaded documents from the original workspace. **Large Language Model**, **LLM2**, and **LLM3** have published concepts and lessons. **Malware** is an empty course. Previous learner responses, sessions, run histories, and model-call records have been cleared from the included database.

## Prerequisites

To install and browse the included courses, you need:

- **Python 3.12**, available as `python` or `python3.12`.
- **Node.js 20.9 or later**, including npm.
- An internet connection for the first setup, which installs dependencies and builds the frontend.

SQLite and its vector extension are installed with the Python dependencies. No separate database server is needed. The application uses ports **3110** for the frontend and **8110** for the API.

AI-powered preparation, tutoring, assessments, and pseudo-student evaluations also require:

- **Ollama**, running locally or on a reachable server, with the `bge-m3` embedding model. For local Ollama, run `ollama pull bge-m3`.
- An **OpenRouter API key** and access to a model that supports the structured responses used by the agents. OpenRouter calls can incur charges.

## Setup and start

From the repository root, run:

```shell
python setup_local.py
python run.py
```

If Python 3.12 is available as `python3.12`, use that command in both steps.

Setup installs dependencies, creates `backend/.env` with a local API token, copies `database/sample.sqlite3` to `backend/data/learnloop.db` when the target does not exist, and builds the frontend. It preserves existing configuration and databases.

Open [LearnLoop](http://127.0.0.1:3110/learn). Keep the terminal open while using the application. Press Ctrl+C to stop the frontend, API, and worker.

The included course materials can be browsed before connecting the AI services. On **Learn**, choose a course and create a learning session to open a published lesson. The **Materials** page shows the uploaded documents. Configure the AI services below before starting model-dependent activities.

## Configure AI services

1. Stop LearnLoop and open `backend/.env`.
2. Leave `ASSIGNMENT_DEMO=false`. Enter your `OPENROUTER_API_KEY` and choose an `OPENROUTER_MODEL` that your account can access.
3. Start Ollama and ensure `bge-m3` is installed. Set `OLLAMA_BASE_URL` if Ollama runs on another host. The default is `http://localhost:11434`.
4. Run `python run.py` again.

To prepare new material, create a course in **Materials** and upload a short UTF-8 text file or a PDF containing selectable text. The worker prepares the course using Ollama embeddings and OpenRouter model calls.

The Agent Workbench includes **Pseudo-student tests** for evaluating agent behavior with simulated learners. These use the configured live model services and prepared course materials. The separate research evaluation bundles and historical experiment outputs are outside this submission.

## Database and project structure

| Path | Purpose |
| --- | --- |
| `frontend/src/app` and `frontend/src/components` | Learner pages, workbench, and API proxy |
| `backend/learnloop/agents` | Expert, Tutoring, and Assessing agents |
| `backend/learnloop/api` and `backend/learnloop/runtime` | API routes, job dispatch, and worker |
| `backend/learnloop/evaluation` | Evaluation and pseudo-student simulation code |
| `backend/learnloop/persistence/database.py` | Database models |
| `database/sample.sqlite3` | Included course database and source documents |
| `backend/data/learnloop.db` | Writable local database, excluded from Git |

Setup creates missing tables from the application models. Existing databases need a separate upgrade if the schema changes. To create a fresh copy of the included courses, set `DATABASE_URL` in `backend/.env` to a new SQLite filename and rerun setup. Setup does not overwrite an existing database.

## Check the application

While the launcher is running, open [API liveness](http://127.0.0.1:8110/health/live). It should report `status: ok`. The [API documentation](http://127.0.0.1:8110/docs) provides an authenticated readiness check. Select **Authorize** and enter the `API_TOKEN` from `backend/.env`.

If a port is in use, stop the process using port 3110 or 8110 and start LearnLoop again. Restart the launcher after changing `backend/.env`.
