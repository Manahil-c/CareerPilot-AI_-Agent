"""
CareerPilot AI - CV Exporter

Creates professional Word resumes from verified
candidate information.

Features:
- Word document generation
- Employment history
- Education
- Certifications
- Technical projects
- Optional approved AI summary
- Safe file exports
- Original resume preservation
"""

import json
import re
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor


BASE_DIR = Path(__file__).resolve().parents[3]

RESUME_PATH = BASE_DIR / "data" / "candidate_resume.json"

OUTPUT_DIR = BASE_DIR / "outputs" / "resumes"


def load_resume_data() -> dict:
    """Load verified candidate resume information."""

    if not RESUME_PATH.exists():
        raise FileNotFoundError(
            f"Resume not found: {RESUME_PATH}"
        )

    with open(RESUME_PATH, "r", encoding="utf-8") as file:
        resume = json.load(file)

    if not isinstance(resume, dict):
        raise ValueError(
            "Resume data must be a JSON object."
        )

    return resume


def safe_filename(value: str) -> str:
    """Convert text into a safe filename."""

    cleaned = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        str(value),
    )

    return cleaned.strip("_")[:80] or "Resume"


def add_section(document, title):
    """Add a section heading."""

    document.add_heading(title, level=2)


def add_bullets(document, items):
    """Add bullet points."""

    for item in items:
        if isinstance(item, str) and item.strip():
            document.add_paragraph(
                item.strip(),
                style="List Bullet",
            )


def configure_document(document):
    """Apply basic professional resume formatting."""

    section = document.sections[0]

    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal_style = document.styles["Normal"]

    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)

    normal_style.font.color.rgb = RGBColor(
        35, 45, 60
    )


def export_cv(
    job_title: str = "General",
    approved_summary: str | None = None,
    approved: bool = False,
) -> str:
    """
    Export a professional Word CV.

    AI-generated summary text is included only
    when explicitly approved.

    The original resume JSON is never modified.
    """

    resume = load_resume_data()

    document = Document()

    configure_document(document)

    # ----------------------------------------
    # CANDIDATE NAME
    # ----------------------------------------

    name = resume.get(
        "name",
        "Candidate",
    )

    document.add_heading(
        name,
        level=0,
    )

    document.add_paragraph(
        resume.get(
            "professional_title",
            "",
        )
    )

    # ----------------------------------------
    # PROFESSIONAL SUMMARY
    # ----------------------------------------

    add_section(
        document,
        "Professional Summary",
    )

    summary = resume.get(
        "professional_summary",
        "",
    )

    if approved_summary and approved:
        summary = approved_summary

    document.add_paragraph(summary)

    # ----------------------------------------
    # EMPLOYMENT HISTORY
    # ----------------------------------------

    add_section(
        document,
        "Professional Experience",
    )

    for job in resume.get(
        "employment_history",
        [],
    ):

        job_title_text = job.get(
            "job_title",
            "",
        )

        company = job.get(
            "company",
            "",
        )

        document.add_heading(
            f"{job_title_text} | {company}",
            level=3,
        )

        start = job.get(
            "start_date",
            "",
        )

        end = job.get(
            "end_date",
            "",
        )

        document.add_paragraph(
            f"{start} - {end}"
        )

        add_bullets(
            document,
            job.get(
                "responsibilities",
                [],
            ),
        )

    # ----------------------------------------
    # EDUCATION
    # ----------------------------------------

    add_section(
        document,
        "Education",
    )

    for education in resume.get(
        "education",
        [],
    ):

        qualification = education.get(
            "qualification",
            "",
        )

        institution = education.get(
            "institution",
            "",
        )

        period = education.get(
            "period",
            "",
        )

        document.add_paragraph(
            f"{qualification}\n"
            f"{institution}\n"
            f"{period}"
        )

    # ----------------------------------------
    # CERTIFICATIONS
    # ----------------------------------------

    add_section(
        document,
        "Certifications & Training",
    )

    for certification in resume.get(
        "certifications",
        [],
    ):

        name = certification.get(
            "name",
            "",
        )

        status = certification.get(
            "status",
            "",
        )

        provider = certification.get(
            "provider",
            "",
        )

        details = [
            value
            for value in [provider, status]
            if value
        ]

        label = name

        if details:
            label += f" ({', '.join(details)})"

        document.add_paragraph(
            label,
            style="List Bullet",
        )

    # ----------------------------------------
    # TECHNICAL PROJECTS
    # ----------------------------------------

    add_section(
        document,
        "Technical Projects",
    )

    for project in resume.get(
        "projects",
        [],
    ):

        document.add_heading(
            project.get(
                "name",
                "",
            ),
            level=3,
        )

        technologies = project.get(
            "technologies",
            [],
        )

        if technologies:
            document.add_paragraph(
                "Technologies: "
                + ", ".join(technologies)
            )

        document.add_paragraph(
            project.get(
                "description",
                "",
            )
        )

    # ----------------------------------------
    # SAVE DOCUMENT
    # ----------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    filename = (
        f"{safe_filename(resume.get('name', 'Candidate'))}"
        f"_{safe_filename(job_title)}"
        f"_{timestamp}.docx"
    )

    output_path = OUTPUT_DIR / filename

    if output_path.exists():
        raise FileExistsError(
            f"Export already exists: {output_path}"
        )

    document.save(output_path)

    return str(output_path)