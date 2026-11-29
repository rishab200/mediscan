import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DOTENV_PATH = ROOT_DIR / ".env"

if DOTENV_PATH.exists():
    load_dotenv(DOTENV_PATH)
else:
    load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me")


def resolve_tesseract_cmd() -> str:
    configured = os.getenv("TESSERACT_CMD")
    if configured:
        return configured

    path_cmd = shutil.which("tesseract")
    if path_cmd:
        return path_cmd

    for candidate in (
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ):
        if candidate.exists():
            return str(candidate)

    return "tesseract"


TESSERACT_CMD = resolve_tesseract_cmd()
DATABASE_PATH = ROOT_DIR / "medi.db"
