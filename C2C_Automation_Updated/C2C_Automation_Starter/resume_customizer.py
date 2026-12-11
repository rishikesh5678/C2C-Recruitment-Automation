
import os
import json
import time
from pathlib import Path

import fitz
from dotenv import load_dotenv
from google import genai

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx2pdf import convert


# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

RESUME_PDF = BASE_DIR / "resume.pdf"
OUTPUT_DOCX = OUTPUT_DIR / "customized_resume.docx"
OUTPUT_PDF = OUTPUT_DIR / "customized_resume.pdf"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"


ADDITIONAL_PROJECT_FACTS = """
Online Submission System:
- College platform for end-semester student submissions.
- Excel sheets are used for handling submission-related records.
- Handles attendance, fee status and assignment status validation.
- Generates submission cards.
- Helps reduce manual submission processing.
- Used in the college's actual semester submission process.

Use these details only when relevant to the target job.
Do not invent additional tools, features or achievements.
"""


# ---------------- TEXT HELPERS ----------------

def clean_text(value):
    """Convert supported values into safe readable text."""

    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (int, float)):
        return str(value)

    if isinstance(value, list):
        return ", ".join(
            clean_text(item)
            for item in value
            if clean_text(item)
        )

    return ""


def format_record(record):
    """
    Format dictionary records such as training and certificates.
    Prevents raw Python dictionaries from appearing in the resume.
    """

    if isinstance(record, str):
        return record.strip()

    if not isinstance(record, dict):
        return clean_text(record)

    preferred_fields = [
        "title",
        "name",
        "degree",
        "institution",
        "provider",
        "company",
        "dates",
        "date",
        "description"
    ]

    parts = []

    for field in preferred_fields:
        value = clean_text(record.get(field))

        if value and value not in parts:
            parts.append(value)

    return " | ".join(parts)


def safe_list(value):
    """Return a list even if Gemini returns a different value."""

    if isinstance(value, list):
        return value

    if isinstance(value, str) and value.strip():
        return [value.strip()]

    return []


# ---------------- PDF TEXT EXTRACTION ----------------

def extract_resume_text():

    print("\nReading original resume PDF...")

    if not RESUME_PDF.exists():
        raise FileNotFoundError("resume.pdf was not found.")

    pdf = fitz.open(RESUME_PDF)

    try:
        pages = [page.get_text("text") for page in pdf]
    finally:
        pdf.close()

    resume_text = "\n".join(pages).strip()

    if not resume_text:
        raise ValueError("No readable text found in resume PDF.")

    print("Resume text extracted successfully.")
    print("Characters extracted:", len(resume_text))

    return resume_text


# ---------------- GEMINI CUSTOMIZATION ----------------

def customize_resume(resume_text, job_role, job_description):

    print("\nSending resume information to Gemini...")

    client = genai.Client(api_key=API_KEY)

    prompt = f"""
You are an expert resume writer and job-description analyst.

Create customized resume content using only genuine candidate
information.

TARGET JOB ROLE:
{job_role}

JOB DESCRIPTION:
{job_description}

ORIGINAL RESUME CONTENT:
{resume_text}

ADDITIONAL VERIFIED PROJECT INFORMATION:
{ADDITIONAL_PROJECT_FACTS}

PROJECT ANALYSIS:

1. Understand what each existing project actually does.
2. Identify features relevant to the target job.
3. Select the most relevant original projects.
4. Rewrite descriptions without changing project facts.
5. Do not invent technologies, responsibilities or achievements.

For a Data Analyst role, the Online Submission System may be
relevant because it involves Excel-based records, structured
student information and validation of submission data.

Do not claim statistical analysis, Power BI dashboards or
Pandas unless independently confirmed by the original resume.

CONTENT RULES:

- Preserve the candidate's real name and contact information.
- Preserve education, internship companies and dates.
- Do not invent experience or qualifications.
- Do not add skills just because the job description mentions them.
- Do not invent certifications.
- Improve wording without changing facts.
- Prioritize relevant skills and projects.
- Keep the resume concise and professional.
- Do not include empty sections.
- Keep dates and company names accurate.

For certifications and training, return each entry as an object
where possible, using these fields:
title, institution, dates, description.

RETURN ONLY VALID JSON:

{{
    "name": "",
    "headline": "",
    "contact": {{
        "location": "",
        "phone": "",
        "email": "",
        "linkedin": "",
        "github": ""
    }},
    "summary": "",
    "skills": [
        {{
            "category": "",
            "items": []
        }}
    ],
    "experience": [
        {{
            "title": "",
            "company": "",
            "dates": "",
            "bullets": []
        }}
    ],
    "projects": [
        {{
            "name": "",
            "technologies": "",
            "dates": "",
            "bullets": []
        }}
    ],
    "education": [
        {{
            "degree": "",
            "institution": "",
            "dates": ""
        }}
    ],
    "certifications": [],
    "training": []
}}
"""

    for attempt in range(1, 4):

        try:

            print(f"\nGemini attempt {attempt}/3...")

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            result = json.loads(response.text)

            required_fields = [
                "name", "headline", "contact", "summary",
                "skills", "experience", "projects",
                "education", "certifications", "training"
            ]

            for field in required_fields:
                if field not in result:
                    raise ValueError(
                        f"Missing field in AI response: {field}"
                    )

            if not isinstance(result["contact"], dict):
                raise ValueError("Invalid contact section.")

            for field in [
                "skills", "experience", "projects",
                "education", "certifications", "training"
            ]:
                if not isinstance(result[field], list):
                    raise ValueError(f"Invalid {field} section.")

            return result

        except Exception as error:

            error_message = str(error).upper()

            temporary_error = any(
                code in error_message
                for code in [
                    "503",
                    "UNAVAILABLE",
                    "429",
                    "RESOURCE_EXHAUSTED"
                ]
            )

            if temporary_error and attempt < 3:

                wait_time = attempt * 10

                print("\nGemini is temporarily busy.")
                print(f"Retrying in {wait_time} seconds...")

                time.sleep(wait_time)

            else:
                raise

    raise RuntimeError("Gemini could not customize the resume.")


# ---------------- DOCUMENT FORMATTING ----------------

def add_section_heading(document, heading):

    paragraph = document.add_paragraph()

    paragraph.paragraph_format.space_before = Pt(9)
    paragraph.paragraph_format.space_after = Pt(4)

    run = paragraph.add_run(heading.upper())

    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(31, 78, 121)

    return paragraph


def add_body_text(document, text, bold=False):

    text = clean_text(text)

    if not text:
        return

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(3)

    run = paragraph.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(9.5)
    run.bold = bold

    return paragraph


def add_bullet(document, text):

    text = format_record(text)

    if not text:
        return

    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.space_after = Pt(2)

    run = paragraph.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(9)

    return paragraph


# ---------------- BUILD FRESH RESUME ----------------

def generate_resume(data):

    print("\nGenerating fresh professional resume...")

    document = Document()

    section = document.sections[0]

    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)

    styles = document.styles

    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(9.5)

    # NAME

    name = document.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = name.add_run(clean_text(data.get("name")) or "Candidate")
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(21)
    run.font.color.rgb = RGBColor(31, 78, 121)

    # HEADLINE

    headline_text = clean_text(data.get("headline"))

    if headline_text:

        headline = document.add_paragraph()
        headline.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run = headline.add_run(headline_text)
        run.bold = True
        run.font.size = Pt(11)

    # CONTACT

    contact = data.get("contact", {})

    contact_items = [
        contact.get("location"),
        contact.get("phone"),
        contact.get("email"),
        contact.get("linkedin"),
        contact.get("github")
    ]

    contact_text = " | ".join(
        clean_text(item)
        for item in contact_items
        if clean_text(item)
    )

    if contact_text:

        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run = paragraph.add_run(contact_text)
        run.font.size = Pt(8)

    # SUMMARY

    if clean_text(data.get("summary")):

        add_section_heading(document, "Professional Summary")
        add_body_text(document, data["summary"])

    # SKILLS

    skills = safe_list(data.get("skills"))

    if skills:

        add_section_heading(document, "Technical Skills")

        for category in skills:

            if not isinstance(category, dict):
                add_bullet(document, category)
                continue

            category_name = (
                clean_text(category.get("category")) or "Skills"
            )

            items = safe_list(category.get("items"))

            item_text = ", ".join(
                format_record(item)
                for item in items
                if format_record(item)
            )

            if item_text:

                paragraph = document.add_paragraph()
                paragraph.paragraph_format.space_after = Pt(3)

                run = paragraph.add_run(category_name + ": ")
                run.bold = True
                run.font.size = Pt(9)

                run = paragraph.add_run(item_text)
                run.font.size = Pt(9)

    # EXPERIENCE

    experience = safe_list(data.get("experience"))

    if experience:

        add_section_heading(document, "Internship Experience")

        for item in experience:

            if not isinstance(item, dict):
                add_bullet(document, item)
                continue

            title = clean_text(item.get("title"))
            company = clean_text(item.get("company"))
            dates = clean_text(item.get("dates"))

            heading_parts = [
                part for part in [title, company, dates] if part
            ]

            if heading_parts:
                add_body_text(
                    document,
                    " | ".join(heading_parts),
                    bold=True
                )

            for bullet in safe_list(item.get("bullets")):
                add_bullet(document, bullet)

    # PROJECTS

    projects = safe_list(data.get("projects"))

    if projects:

        add_section_heading(document, "Projects")

        for project in projects:

            if not isinstance(project, dict):
                add_bullet(document, project)
                continue

            project_name = clean_text(project.get("name"))
            technologies = clean_text(project.get("technologies"))
            dates = clean_text(project.get("dates"))

            heading_parts = [
                part for part in [
                    project_name,
                    technologies,
                    dates
                ] if part
            ]

            if heading_parts:
                add_body_text(
                    document,
                    " | ".join(heading_parts),
                    bold=True
                )

            for bullet in safe_list(project.get("bullets")):
                add_bullet(document, bullet)

    # EDUCATION

    education = safe_list(data.get("education"))

    if education:

        add_section_heading(document, "Education")

        for item in education:

            if not isinstance(item, dict):
                add_bullet(document, item)
                continue

            degree = clean_text(item.get("degree"))
            institution = clean_text(item.get("institution"))
            dates = clean_text(item.get("dates"))

            education_parts = [
                part for part in [degree, institution, dates] if part
            ]

            if education_parts:
                add_body_text(
                    document,
                    " | ".join(education_parts)
                )

    # CERTIFICATIONS

    certifications = safe_list(data.get("certifications"))

    if certifications:

        add_section_heading(document, "Certifications")

        for certificate in certifications:
            add_bullet(document, certificate)

    # TRAINING

    training_items = safe_list(data.get("training"))

    if training_items:

        add_section_heading(document, "Training")

        for training in training_items:
            add_bullet(document, training)

    # SAVE DOCUMENT

    document.save(OUTPUT_DOCX)

    print("\nCustomized Word resume generated:")
    print(OUTPUT_DOCX)


# ---------------- EXPORT PDF ----------------

def export_pdf():

    print("\nExporting Word resume to PDF...")

    convert(
        str(OUTPUT_DOCX),
        str(OUTPUT_PDF)
    )

    print("\nCustomized PDF generated:")
    print(OUTPUT_PDF)


# ---------------- MAIN PROGRAM ----------------

def main():

    print("\nC2C AI Resume Generator")
    print("----------------------")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not API_KEY:
        print("Gemini API key missing. Check your .env file.")
        return

    job_role = input("\nEnter target job role: ").strip()

    if not job_role:
        print("Job role cannot be empty.")
        return

    print("\nPaste the job description.")
    print("Type END on a new line when finished.")

    description_lines = []

    while True:

        line = input()

        if line.strip().upper() == "END":
            break

        description_lines.append(line)

    job_description = "\n".join(description_lines).strip()

    if not job_description:
        print("Job description cannot be empty.")
        return

    try:

        # 1. Extract original resume.
        resume_text = extract_resume_text()

        # 2. Customize content using Gemini.
        data = customize_resume(
            resume_text,
            job_role,
            job_description
        )

        # 3. Display selected projects.
        print("\nProjects selected by Gemini:")

        for project in data.get("projects", []):

            if isinstance(project, dict):
                print("-", clean_text(project.get("name")) or "Unnamed project")
            else:
                print("-", format_record(project))

        # 4. Generate fresh resume.
        generate_resume(data)

        # 5. Export PDF.
        export_pdf()

        print("\n--------------------------------")
        print("RESUME GENERATION COMPLETED")
        print("--------------------------------")
        print("Original resume remains unchanged.")

    except Exception as error:

        print("\nAn error occurred:", error)


if __name__ == "__main__":
    main()
