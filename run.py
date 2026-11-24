"""Run the local API, worker and production frontend together."""
import os
import shutil
import socket
import subprocess
import sys
import time

from setup_local import BACKEND, FRONTEND, PYTHON


def start():
    if not PYTHON.is_file() or not (FRONTEND / ".next" / "BUILD_ID").is_file():
        raise SystemExit("Run python setup_local.py first.")
    if sys.prefix != str(PYTHON.parents[1]):
        return subprocess.call([PYTHON, __file__])

    sys.path.insert(0, str(BACKEND))
    from learnloop.core.config import get_settings

    settings = get_settings()
    token = settings.api_token.get_secret_value()
    if not token:
        raise SystemExit("Set API_TOKEN in backend/.env or run setup on a fresh checkout.")
    for port in (8110, 3110):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(f"Port {port} is already in use. Stop the other instance first.") from None

    frontend_env = {**os.environ, "LEARNLOOP_API_TOKEN": token, "LEARNLOOP_BACKEND_URL": "http://127.0.0.1:8110"}
    commands = [
        ([PYTHON, "-m", "uvicorn", "learnloop.main:app", "--host", "127.0.0.1", "--port", "8110"], BACKEND, None),
        ([PYTHON, "-m", "learnloop.worker"], BACKEND, None),
        ([shutil.which("node") or "node", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", "3110"], FRONTEND, frontend_env),
    ]
    children = []
    try:
        for cmd, cwd, env in commands:
            children.append(subprocess.Popen(cmd, cwd=cwd, env=env))
        print("LearnLoop: http://127.0.0.1:3110/learn  (Ctrl+C to stop)", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        return next(child.returncode for child in children if child.returncode is not None) or 1
    except KeyboardInterrupt:
        return 0
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    try:
        sys.exit(start())
    except KeyboardInterrupt:
        sys.exit(0)
