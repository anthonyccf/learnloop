"""Install pinned dependencies and prepare the local database. Run with Python 3.12."""
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PYTHON = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def prepare_database():
    # This stage runs inside the installed environment so it reads the same settings as the API.
    sys.path.insert(0, str(BACKEND))
    from sqlalchemy.engine import make_url
    from learnloop.core.config import get_settings
    from learnloop.persistence.database import Base, make_engine

    os.chdir(BACKEND)
    settings = get_settings()
    if not settings.uses_sqlite:
        raise SystemExit("The assignment launcher requires a SQLite DATABASE_URL.")
    db = Path(make_url(settings.database_url.get_secret_value()).database)
    db.parent.mkdir(parents=True, exist_ok=True)
    if not db.exists():
        # Publish the complete seed only if the destination is still absent.
        with tempfile.NamedTemporaryFile(dir=db.parent, delete=False) as tmp:
            staged = Path(tmp.name)
        try:
            shutil.copyfile(ROOT / "database" / "sample.sqlite3", staged)
            try:
                os.link(staged, db)
            except FileExistsError:
                pass
        finally:
            staged.unlink()
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        Base.metadata.create_all(engine)
    finally:
        engine.dispose()


def install():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if sys.version_info[:2] != (3, 12) or not npm:
        raise SystemExit("Install Python 3.12 and Node.js 20.9+ with npm, then rerun setup.")
    if not PYTHON.exists():
        venv.create(BACKEND / ".venv", with_pip=True)
    subprocess.run([PYTHON, "-m", "pip", "install", "-r", "requirements.lock.txt"], cwd=BACKEND, check=True)
    config = BACKEND / ".env"
    if not config.exists():
        template = (BACKEND / ".env.example").read_text(encoding="utf-8")
        with config.open("x", encoding="utf-8") as handle:
            handle.write(template.replace("REPLACE_WITH_A_RANDOM_LOCAL_BACKEND_TOKEN", secrets.token_urlsafe(32)))
    subprocess.run([PYTHON, __file__, "--database"], check=True)
    subprocess.run([npm, "ci", "--no-fund", "--no-audit"], cwd=FRONTEND, check=True)
    subprocess.run([npm, "run", "build"], cwd=FRONTEND, check=True)
    print("Setup complete. Start LearnLoop with python run.py.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--database"]:
        prepare_database()
    else:
        install()
