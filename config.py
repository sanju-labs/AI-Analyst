"""
IntelliSync Configuration
─────────────────────────
All tunables in one place. Change models, tokens, search limits here.
Keys load from Streamlit secrets (cloud) or .env (local).
"""

import os

# ── Try loading .env for local dev ──────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Helper: Streamlit secrets → env fallback ────────────────────────────────
def _secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


# ── API Keys ────────────────────────────────────────────────────────────────
OPENAI_API_KEY   = _secret("OPENAI_API_KEY")
TAVILY_API_KEY   = _secret("TAVILY_API_KEY")
JSEARCH_API_KEY  = _secret("JSEARCH_API_KEY")      # RapidAPI key for JSearch

# ── Model Configuration ─────────────────────────────────────────────────────
MODEL_FAST       = "gpt-4o-mini"          # Default for all agents
MODEL_POWER      = "gpt-4o"               # Report Writer (M1) + Analyst (M2)

# ── Token Limits ─────────────────────────────────────────────────────────────
MAX_TOKENS_FAST  = 1024                   # Keep outputs lean
MAX_TOKENS_POWER = 2048                   # More room for final reports
TEMPERATURE_FAST = 0.20                  # Focused, deterministic
TEMPERATURE_POWER= 0.60                   # Slightly creative for reports

# ── Search Settings ──────────────────────────────────────────────────────────
TAVILY_MAX_RESULTS   = 5
JSEARCH_MAX_RESULTS  = 15
JSEARCH_DATE_POSTED  = "month"            # all, today, 3days, week, month

# ── Agent Settings ───────────────────────────────────────────────────────────
AGENT_VERBOSE    = False                  # Set True for debug
AGENT_MAX_ITER   = 3                      # Max reasoning loops per agent
CREW_VERBOSE     = False                  # Crew-level logging

# ── Intake Questions ─────────────────────────────────────────────────────────
MODULE1_QUESTIONS = [
    ("company",    "What company or business would you like me to analyze? (Name or brief description)"),
    ("industry",   "What industry does this company operate in?"),
    ("geography",  "Where is this company based or which regions does it operate in?"),
    ("size",       "What's the approximate company size? (startup / SME / mid-market / enterprise)"),
    ("age",        "How old is this company? (years or approximate)"),
    ("concern",    "Any specific concern or question you want the report to address?"),
    ("audience",   "Who is this report for? (yourself / board / investors / team)"),
]

MODULE2_QUESTIONS = [
    ("current_title",  "What's your current job title?"),
    ("experience",     "How many years of experience do you have?"),
    ("salary",         "What's your current salary? (approximate is fine)"),
    ("location",       "What's your preferred job location?"),
    ("remote",         "Remote preference? (remote / hybrid / on-site / flexible)"),
    ("desired_title",  "What role are you targeting next?"),
    ("priority",       "What matters most? (salary / growth / work-life balance / stability)"),
    ("resume",         "__UPLOAD__"),       # Special flag — triggers file uploader
    ("dislike",        "What do you dislike about your current role?"),
]

# ── Section → Agent Mapping (for counter-question reruns) ────────────────────
MODULE1_SECTION_MAP = {
    "company snapshot":   "research",
    "market overview":    "research",
    "historical":        "research",
    "current position":  "research",
    "competitor":        "competitor",
    "geopolitical":      "geopolitical",
    "trend":             "trend",
    "swot":              "swot",
    "changes needed":    "report",
    "focus areas":       "report",
    "forecast":          "report",
}

MODULE2_SECTION_MAP = {
    "profile summary":    "resume",
    "resume":            "resume",
    "gap analysis":      "resume",
    "market snapshot":   "job_research",
    "job opportunities": "job_research",
    "company scorecard": "culture",
    "action plan":       "analyst",
}

# ── Set env for CrewAI / OpenAI ──────────────────────────────────────────────
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
os.environ["OPENAI_MODEL_NAME"] = MODEL_FAST
