"""
CareerPilot AI - PDF Resume Reader

Reads the candidate's original PDF resume.
Does not modify or replace the PDF.
"""

from pathlib import Path

import pymupdf


BASE_DIR = Path(__file__).resolve().parents[3]

RESUME_PATH = (
    BASE_DIR
    / "data"
    / "resumes"
    / "Minahil_Iqbal_Resume_Cloud_AI_DevOpsEngineer.pdf"
)


def load_resume_text() -> str:
    """Extract text from the original PDF resume."""

    if not RESUME_PATH.is_file():
        raise FileNotFoundError(
            f"Resume PDF not found: {RESUME_PATH}"
        )

    with pymupdf.open(RESUME_PATH) as document:
        text = "\n".join(
            page.get_text(sort=True)
            for page in document
        )

    text = text.strip()

    if not text:
        raise ValueError(
            "No readable text found in the resume PDF."
        )

    return text