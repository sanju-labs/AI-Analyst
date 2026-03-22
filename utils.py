"""
IntelliSync Utilities
─────────────────────
Resume parsing, web search, job search, counter-question routing.
"""

import json
import io
import re
import requests
from typing import Optional
from openai import OpenAI
import config


# ═══════════════════════════════════════════════════════════════════════════════
# RESUME PARSING
# ═══════════════════════════════════════════════════════════════════════════════

def parse_resume(uploaded_file) -> str:
    """Extract text from PDF or DOCX. Returns plain text."""
    name = uploaded_file.name.lower()
    data = uploaded_file.read()

    if name.endswith(".pdf"):
        return _parse_pdf(data)
    elif name.endswith(".docx"):
        return _parse_docx(data)
    else:
        raise ValueError("Only PDF and DOCX files are accepted.")


def _parse_pdf(data: bytes) -> str:
    import pdfplumber
    text_parts = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text()
            if txt:
                text_parts.append(txt)
    return "\n".join(text_parts).strip()


def _parse_docx(data: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def validate_upload(uploaded_file) -> tuple[bool, str]:
    """Validate file type and size. Returns (ok, message)."""
    if uploaded_file is None:
        return False, "No file uploaded."
    name = uploaded_file.name.lower()
    if not (name.endswith(".pdf") or name.endswith(".docx")):
        return False, "Only .pdf and .docx files are allowed."
    if uploaded_file.size > 10 * 1024 * 1024:  # 10 MB
        return False, "File too large. Max 10 MB."
    return True, "OK"


# ═══════════════════════════════════════════════════════════════════════════════
# WEB SEARCH — TAVILY
# ═══════════════════════════════════════════════════════════════════════════════

def tavily_search(query: str, max_results: int = None) -> str:
    """Search the web via Tavily API. Returns formatted results string."""
    max_results = max_results or config.TAVILY_MAX_RESULTS
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=config.TAVILY_API_KEY)
        response = client.search(query, max_results=max_results)
        results = []
        for r in response.get("results", []):
            results.append(f"Title: {r.get('title', '')}\nURL: {r.get('url', '')}\nContent: {r.get('content', '')}\n")
        return "\n---\n".join(results) if results else "No results found."
    except Exception as e:
        return f"Search error: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
# JOB SEARCH — JSEARCH (RAPIDAPI)
# ═══════════════════════════════════════════════════════════════════════════════

def jsearch_jobs(query: str, location: str = "", max_results: int = None) -> str:
    """Search jobs via JSearch API on RapidAPI. Returns formatted listings."""
    max_results = max_results or config.JSEARCH_MAX_RESULTS
    if not config.JSEARCH_API_KEY:
        return _tavily_job_fallback(query, location)

    search_query = f"{query} in {location}" if location else query
    try:
        url = "https://jsearch.p.rapidapi.com/search"
        params = {
            "query": search_query,
            "page": "1",
            "num_pages": "2",
            "date_posted": config.JSEARCH_DATE_POSTED,
        }
        headers = {
            "X-RapidAPI-Key": config.JSEARCH_API_KEY,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json().get("data", [])[:max_results]

        if not data:
            return _tavily_job_fallback(query, location)

        listings = []
        for i, job in enumerate(data, 1):
            salary = _format_salary(job)
            listings.append(
                f"{i}. {job.get('job_title', 'N/A')}\n"
                f"   Company: {job.get('employer_name', 'N/A')}\n"
                f"   Location: {job.get('job_city', '')}, {job.get('job_country', '')}\n"
                f"   Salary: {salary}\n"
                f"   Apply: {job.get('job_apply_link', 'N/A')}\n"
                f"   Posted: {job.get('job_posted_at_datetime_utc', 'N/A')[:10] if job.get('job_posted_at_datetime_utc') else 'N/A'}\n"
                f"   Description snippet: {(job.get('job_description', '')[:200])}\n"
            )
        return "\n".join(listings)
    except Exception as e:
        return _tavily_job_fallback(query, location)


def _format_salary(job: dict) -> str:
    """Format salary range from JSearch data."""
    min_sal = job.get("job_min_salary")
    max_sal = job.get("job_max_salary")
    period = job.get("job_salary_period", "")
    currency = job.get("job_salary_currency", "USD")
    if min_sal and max_sal:
        return f"{currency} {min_sal:,.0f} – {max_sal:,.0f} {period}".strip()
    elif min_sal:
        return f"{currency} {min_sal:,.0f}+ {period}".strip()
    return "Not disclosed"


def _tavily_job_fallback(query: str, location: str) -> str:
    """Fallback: use Tavily to search for job listings."""
    search = f"{query} jobs {location} site:linkedin.com OR site:indeed.com OR site:glassdoor.com"
    return tavily_search(search, max_results=8)


# ═══════════════════════════════════════════════════════════════════════════════
# COUNTER-QUESTION ROUTING
# ═══════════════════════════════════════════════════════════════════════════════

def identify_section(question: str, module: str) -> Optional[str]:
    """Use LLM to identify which report section the counter-question targets."""
    section_map = config.MODULE1_SECTION_MAP if module == "module1" else config.MODULE2_SECTION_MAP
    sections = list(section_map.keys())

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.MODEL_FAST,
        max_tokens=50,
        temperature=0,
        messages=[
            {"role": "system", "content": (
                f"You are a classifier. Given a user question about a report, identify which section it targets.\n"
                f"Sections: {', '.join(sections)}\n"
                f"Reply with ONLY the section name from the list above. If unclear, reply 'unknown'."
            )},
            {"role": "user", "content": question},
        ],
    )
    answer = resp.choices[0].message.content.strip().lower()
    for section_key in section_map:
        if section_key in answer:
            return section_map[section_key]
    return None


# ═══════════════════════════════════════════════════════════════════════════════
# SUMMARY GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

def generate_intake_summary(answers: dict, module: str) -> str:
    """Generate a bullet-point summary of intake answers for confirmation."""
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    context = json.dumps(answers, indent=2)
    module_name = "Business Intelligence" if module == "module1" else "Career & Job Intelligence"

    resp = client.chat.completions.create(
        model=config.MODEL_FAST,
        max_tokens=300,
        temperature=0.1,
        messages=[
            {"role": "system", "content": (
                f"Summarise this {module_name} intake in 4–5 bullet points. "
                "Be concise. Use • as bullet character. No headers."
            )},
            {"role": "user", "content": context},
        ],
    )
    return resp.choices[0].message.content.strip()


# ═══════════════════════════════════════════════════════════════════════════════
# LINKEDIN TITLE GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

def generate_linkedin_titles(career_report: str) -> list[str]:
    """Generate 3 LinkedIn post titles from the career report insights."""
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.MODEL_FAST,
        max_tokens=150,
        temperature=0.6,
        messages=[
            {"role": "system", "content": (
                "You generate LinkedIn post titles. Given a career report, pick the strongest "
                "insight and create exactly 3 engaging post title variations. "
                "Reply as a JSON array of 3 strings. No markdown, no explanation."
            )},
            {"role": "user", "content": career_report[:3000]},
        ],
    )
    try:
        raw = resp.choices[0].message.content.strip()
        raw = re.sub(r"^```json\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        return json.loads(raw)[:3]
    except Exception:
        return [
            "What I Learned Switching Careers in 2025",
            "The Skills That Actually Matter Right Now",
            "My Career Pivot: Lessons from the Job Market",
        ]


def generate_linkedin_post(title: str, career_report: str) -> str:
    """Generate a LinkedIn post from a chosen title and career insights."""
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=config.MODEL_FAST,
        max_tokens=400,
        temperature=0.55,
        messages=[
            {"role": "system", "content": (
                "Write a LinkedIn post. 1–2 paragraphs, natural professional tone. "
                "No bullet points, no hashtags, no emojis. "
                "Hook in first line. Personal yet insightful."
            )},
            {"role": "user", "content": f"Title: {title}\n\nCareer context:\n{career_report[:2000]}"},
        ],
    )
    post = resp.choices[0].message.content.strip()

    # Tone match pass
    resp2 = client.chat.completions.create(
        model=config.MODEL_FAST,
        max_tokens=400,
        temperature=0.3,
        messages=[
            {"role": "system", "content": (
                "You are a tone editor. Refine this LinkedIn post to sound professional "
                "but human — not corporate-stiff, not influencer-cringe. "
                "Keep it 1–2 paragraphs. No hashtags, no emojis. Return only the final post."
            )},
            {"role": "user", "content": post},
        ],
    )
    return resp2.choices[0].message.content.strip()
