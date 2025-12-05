import os
from io import BytesIO
from typing import Dict, Any

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import PyPDF2  # pip install PyPDF2

# If you want to use an external LLM, import its client here.
# Example (pseudo):
# from your_ai_client import call_ai_model

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# ---------- Helpers ----------

def extract_text_from_pdf(file_stream: BytesIO) -> str:
    """Extract text from a PDF file-like object."""
    reader = PyPDF2.PdfReader(file_stream)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text.strip()


def call_llm_block(prompt: str) -> str:
    """Single helper to call your AI model.

    Replace the body with actual API call to Wrap AI / OpenAI / any LLM and
    return the text response.
    """
    # TODO: integrate your real AI backend here.
    # Example (pseudo-code):
    # response = call_ai_model(prompt=prompt)
    # return response["text"]

    return "DUMMY_RESPONSE – replace call_llm_block() with real AI call."


def identify_domain(resume_text: str) -> str:
    prompt = f"""
You are an expert career analyst. Read the following resume text and classify the primary domain.

Domains allowed: IT, Medical, Non-tech.

Resume:
{resume_text}

Answer with ONE word only: IT, Medical, or Non-tech.
""".strip()

    result = call_llm_block(prompt)
    # simple post-processing: take first word, title-case it
    domain = result.strip().split()[0].replace("-", "").title()
    if domain not in ["IT", "Medical", "Non-tech"]:
        domain = "Non-tech"
    return domain


def extract_skills(resume_text: str, domain: str) -> Dict[str, Any]:
    prompt = f"""
You are an expert resume analyzer.

Extract a clean list of skills from this {domain} resume.
Group them into:
- technical_skills
- soft_skills
- tools_and_technologies

Return ONLY valid JSON with keys: technical_skills, soft_skills, tools_and_technologies.
Each value must be a list of strings.

Resume:
{resume_text}
""".strip()

    raw = call_llm_block(prompt)
    import json
    try:
        data = json.loads(raw)
        # basic safety
        for key in ["technical_skills", "soft_skills", "tools_and_technologies"]:
            if key not in data or not isinstance(data[key], list):
                data[key] = []
        return data
    except Exception:
        # Fallback dummy data so the app works even without a real AI backend
        return {
            "technical_skills": ["Python", "HTML", "CSS"],
            "soft_skills": ["Communication", "Teamwork"],
            "tools_and_technologies": ["Git", "VS Code"],
        }


def generate_feedback(resume_text: str, domain: str, skills: Dict[str, Any]) -> Dict[str, Any]:
    skills_str = ", ".join(
        skills.get("technical_skills", [])
        + skills.get("soft_skills", [])
        + skills.get("tools_and_technologies", [])
    )

    prompt = f"""
You are a professional resume coach.

Given:
- Domain: {domain}
- Skills: {skills_str}
- Resume text:
{resume_text}

1. List 3–5 main strengths of this resume.
2. List 3–5 weaknesses or gaps.
3. Provide 5–8 concrete improvement suggestions (actionable, concise).

Return ONLY valid JSON with keys:
- strengths (list of strings)
- weaknesses (list of strings)
- suggestions (list of strings)
""".strip()

    raw = call_llm_block(prompt)
    import json
    try:
        data = json.loads(raw)
        for key in ["strengths", "weaknesses", "suggestions"]:
            if key not in data or not isinstance(data[key], list):
                data[key] = []
        return data
    except Exception:
        # Fallback content
        return {
            "strengths": [
                "Clear summary section.",
                "Relevant work experience is listed in reverse chronological order.",
            ],
            "weaknesses": [
                "Skills section could be more structured.",
                "Limited quantification of achievements.",
            ],
            "suggestions": [
                "Add measurable metrics to your key achievements (e.g., 'improved processing time by 20%').",
                "Group skills into clear categories such as 'Technical', 'Tools', and 'Soft Skills'.",
                "Ensure consistent formatting of dates and job titles.",
            ],
        }


def analyze_resume(resume_text: str) -> Dict[str, Any]:
    domain = identify_domain(resume_text)
    skills = extract_skills(resume_text, domain)
    feedback = generate_feedback(resume_text, domain, skills)

    return {
        "domain": domain,
        "skills": skills,
        "strengths": feedback["strengths"],
        "weaknesses": feedback["weaknesses"],
        "suggestions": feedback["suggestions"],
    }


# ---------- Routes ----------


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")
    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    filename = secure_filename(file.filename)
    if not filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file."}), 400

    # Read file content into memory
    file_bytes = BytesIO(file.read())
    text = extract_text_from_pdf(file_bytes)

    if not text:
        return jsonify({"error": "Could not extract text from PDF."}), 400

    analysis = analyze_resume(text)

    return jsonify({"success": True, "analysis": analysis})


if __name__ == "__main__":
    app.run(debug=True)
