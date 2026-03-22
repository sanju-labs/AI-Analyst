"""
IntelliSync Engine
──────────────────
CrewAI agents, tasks, and crew orchestration for both modules.
"""

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
import config
import utils


# ═══════════════════════════════════════════════════════════════════════════════
# TOOLS
# ═══════════════════════════════════════════════════════════════════════════════

@tool("Web Search")
def web_search_tool(query: str) -> str:
    """Search the web for current information on any topic."""
    return utils.tavily_search(query)

@tool("Job Search")
def job_search_tool(query: str, location: str = "") -> str:
    """Search for live job postings with title, company, salary, and apply links."""
    return utils.jsearch_jobs(query, location)


# ═══════════════════════════════════════════════════════════════════════════════
# LLM INSTANCES
# ═══════════════════════════════════════════════════════════════════════════════

llm_fast = LLM(
    model=f"openai/{config.MODEL_FAST}",
    temperature=config.TEMPERATURE_FAST,
    max_tokens=config.MAX_TOKENS_FAST,
)

llm_power = LLM(
    model=f"openai/{config.MODEL_POWER}",
    temperature=config.TEMPERATURE_POWER,
    max_tokens=config.MAX_TOKENS_POWER,
)


# ═══════════════════════════════════════════════════════════════════════════════
# MODULE 1 — BUSINESS INTELLIGENCE AGENTS
# ═══════════════════════════════════════════════════════════════════════════════

def _m1_research_agent() -> Agent:
    return Agent(
        role="Market Research Analyst",
        goal="Gather comprehensive market data, news, financials, and company background",
        backstory="Senior analyst with 15 years covering global markets. You find hard numbers and cite sources.",
        llm=llm_fast,
        tools=[web_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m1_competitor_agent() -> Agent:
    return Agent(
        role="Competitive Intelligence Specialist",
        goal="Identify top 3-5 competitors, their positioning, strengths, weaknesses, and recent moves",
        backstory="Ex-strategy consultant. You map competitive landscapes and spot threats fast.",
        llm=llm_fast,
        tools=[web_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m1_geopolitical_agent() -> Agent:
    return Agent(
        role="Geopolitical Risk Analyst",
        goal="Assess regulatory, political, and trade risks relevant to the company's markets",
        backstory="Former policy advisor. You rate risks as High/Medium/Low with clear rationale.",
        llm=llm_fast,
        tools=[web_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m1_trend_agent() -> Agent:
    return Agent(
        role="Industry Trend Forecaster",
        goal="Map current vs future industry state, identify emerging opportunities and disruptions",
        backstory="Futurist and tech analyst. You spot what's next before the market does.",
        llm=llm_fast,
        tools=[web_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m1_swot_agent() -> Agent:
    return Agent(
        role="SWOT Strategist",
        goal="Build an evidence-backed SWOT analysis synthesizing all research findings",
        backstory="Strategy lead who only includes SWOT items backed by data. No fluff.",
        llm=llm_fast,
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m1_report_agent() -> Agent:
    return Agent(
        role="Business Intelligence Report Writer",
        goal="Compile all analysis into a structured, scannable executive report",
        backstory="Expert report writer. You produce crisp, visual, token-efficient documents. Bullets over paragraphs.",
        llm=llm_power,  # GPT-4o for final report
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# MODULE 1 — TASKS & CREW
# ═══════════════════════════════════════════════════════════════════════════════

def run_module1(inputs: dict) -> str:
    """Run the full Module 1 Business Intelligence pipeline."""
    company = inputs.get("company", "")
    industry = inputs.get("industry", "")
    geography = inputs.get("geography", "")
    size = inputs.get("size", "")
    age = inputs.get("age", "")
    concern = inputs.get("concern", "")
    audience = inputs.get("audience", "")

    context_block = (
        f"Company: {company}\nIndustry: {industry}\nGeography: {geography}\n"
        f"Size: {size}\nAge: {age}\nConcern: {concern}\nAudience: {audience}"
    )

    # Agents
    research   = _m1_research_agent()
    competitor = _m1_competitor_agent()
    geopolitical = _m1_geopolitical_agent()
    trend      = _m1_trend_agent()
    swot       = _m1_swot_agent()
    report     = _m1_report_agent()

    # Parallel tasks (async)
    t_research = Task(
        description=f"Research this company thoroughly. Find market data, financials, news, history, current position.\n\n{context_block}",
        expected_output="Market size, growth rate, key milestones, revenue signals, company strengths and weaknesses. Use bullet points.",
        agent=research,
        async_execution=True,
    )
    t_competitor = Task(
        description=f"Identify top 3-5 competitors for this company. Analyse their strengths, weaknesses, and threat level.\n\n{context_block}",
        expected_output="Competitor list with: Name | Key Strength | Key Weakness | Threat Level (High/Medium/Low).",
        agent=competitor,
        async_execution=True,
    )
    t_geopolitical = Task(
        description=f"Assess geopolitical, regulatory, and trade risks for this company's operating regions.\n\n{context_block}",
        expected_output="Risks categorised as High / Medium / Low with brief rationale for each.",
        agent=geopolitical,
        async_execution=True,
    )
    t_trend = Task(
        description=f"Analyse current vs future industry state. What opportunities and disruptions are emerging?\n\n{context_block}",
        expected_output="Current State | Future State | Opportunity — formatted as brief table rows.",
        agent=trend,
        async_execution=True,
    )

    # Sequential tasks (depend on parallel outputs)
    t_swot = Task(
        description="Synthesize all research into a SWOT analysis. Every point must be backed by evidence from the research.",
        expected_output="SWOT with 3 bullets each for Strengths, Weaknesses, Opportunities, Threats.",
        agent=swot,
        context=[t_research, t_competitor, t_geopolitical, t_trend],
    )
    t_report = Task(
        description=(
            "Compile ALL findings into the final report using EXACTLY this structure:\n\n"
            "COMPANY SNAPSHOT\n• Founded / Industry / Geography / Size / Model\n\n"
            "MARKET OVERVIEW\n• Market size / Growth rate / Key drivers\n\n"
            "HISTORICAL PERFORMANCE\n• Key milestones / Past challenges / Growth path\n\n"
            "CURRENT POSITION\n• Market share / Revenue signals / Strengths / Weaknesses\n\n"
            "COMPETITOR MATRIX\nName | Strength | Weakness | Threat Level\n\n"
            "GEOPOLITICAL RISKS\n• High: ...\n• Medium: ...\n• Low: ...\n\n"
            "TREND ANALYSIS\nCurrent State | Future State | Opportunity\n\n"
            "SWOT\nStrengths: • • •\nWeaknesses: • • •\nOpportunities: • • •\nThreats: • • •\n\n"
            "CHANGES NEEDED\n• Immediate: ...\n• Short term: ...\n• Long term: ...\n\n"
            "TOP 5 FOCUS AREAS\n1. ... 2. ... 3. ... 4. ... 5. ...\n\n"
            "FORECAST\n• If acts: ...\n• If does not act: ...\n\n"
            f"Report audience: {audience}. Keep it scannable and token-efficient."
        ),
        expected_output="Complete structured report following the exact template. Bullets, not paragraphs.",
        agent=report,
        context=[t_research, t_competitor, t_geopolitical, t_trend, t_swot],
    )

    crew = Crew(
        agents=[research, competitor, geopolitical, trend, swot, report],
        tasks=[t_research, t_competitor, t_geopolitical, t_trend, t_swot, t_report],
        process=Process.sequential,
        verbose=config.CREW_VERBOSE,
    )

    result = crew.kickoff()
    return str(result)


# ═══════════════════════════════════════════════════════════════════════════════
# MODULE 2 — CAREER & JOB INTELLIGENCE AGENTS
# ═══════════════════════════════════════════════════════════════════════════════

def _m2_resume_agent() -> Agent:
    return Agent(
        role="Resume Auditor",
        goal="Analyse the resume against the desired role, find gaps, suggest rewrites",
        backstory="Career coach with 10 years experience. You spot resume gaps instantly and give actionable fixes.",
        llm=llm_fast,
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m2_job_research_agent() -> Agent:
    return Agent(
        role="Job Market Researcher",
        goal="Find live job postings, salary data, and market demand for the target role",
        backstory="Recruitment analyst who tracks real-time job market trends and salary benchmarks.",
        llm=llm_fast,
        tools=[web_search_tool, job_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m2_culture_agent() -> Agent:
    return Agent(
        role="Company Culture Analyst",
        goal="Score potential employers on culture, stability, work-life balance, and growth opportunities",
        backstory="Organizational psychologist. You rate companies on 5-point scales using reviews and public data.",
        llm=llm_fast,
        tools=[web_search_tool],
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m2_analyst_agent() -> Agent:
    return Agent(
        role="Career Intelligence Analyst",
        goal="Synthesize resume audit + market data + culture insights into a unified career brief",
        backstory="Senior career strategist who connects the dots between skills, market, and opportunity.",
        llm=llm_power,  # GPT-4o for synthesis
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m2_offer_agent() -> Agent:
    return Agent(
        role="Offer Comparator",
        goal="Rank job opportunities and build a clear comparison output",
        backstory="Compensation analyst. You rank opportunities based on the user's stated priorities.",
        llm=llm_fast,
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )

def _m2_report_agent() -> Agent:
    return Agent(
        role="Career Report Writer",
        goal="Compile all career intelligence into a structured, scannable final report",
        backstory="Expert report writer specialising in career briefs. Token-efficient, actionable format.",
        llm=llm_fast,
        verbose=config.AGENT_VERBOSE,
        max_iter=config.AGENT_MAX_ITER,
        allow_delegation=False,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# MODULE 2 — TASKS & CREW
# ═══════════════════════════════════════════════════════════════════════════════

def run_module2(inputs: dict) -> str:
    """Run the full Module 2 Career & Job Intelligence pipeline."""
    resume_text = inputs.get("resume_text", "No resume provided.")
    desired     = inputs.get("desired_title", "")
    location    = inputs.get("location", "")
    experience  = inputs.get("experience", "")
    salary      = inputs.get("salary", "")
    remote      = inputs.get("remote", "")
    priority    = inputs.get("priority", "")
    current     = inputs.get("current_title", "")
    dislike     = inputs.get("dislike", "")

    profile_block = (
        f"Current Title: {current}\nDesired Title: {desired}\nExperience: {experience}\n"
        f"Current Salary: {salary}\nLocation: {location}\nRemote Pref: {remote}\n"
        f"Priority: {priority}\nDislikes about current role: {dislike}"
    )

    # Agents
    resume_agt   = _m2_resume_agent()
    job_research = _m2_job_research_agent()
    culture      = _m2_culture_agent()
    analyst      = _m2_analyst_agent()
    offer        = _m2_offer_agent()
    report       = _m2_report_agent()

    # Parallel tasks
    t_resume = Task(
        description=(
            f"Audit this resume against the desired role of '{desired}'.\n\n"
            f"Profile:\n{profile_block}\n\n"
            f"Resume Content:\n{resume_text[:4000]}"
        ),
        expected_output="Missing skills, weak sections, keywords to add, top rewrite suggestion. Bullet format.",
        agent=resume_agt,
        async_execution=True,
    )
    t_job_research = Task(
        description=(
            f"Search for live job postings for '{desired}' in '{location}' "
            f"(remote preference: {remote}). Find 5-15 positions with salary data. "
            f"Also report overall market demand and salary range for this role."
        ),
        expected_output=(
            "Salary range for role, market demand (High/Medium/Low), top skills employers want, "
            "and a numbered list of 5-15 job postings each with: title, company, location, salary, apply link."
        ),
        agent=job_research,
        async_execution=True,
    )
    t_culture = Task(
        description=(
            f"Research and score companies commonly hiring for '{desired}' roles in '{location}'. "
            f"User priority: {priority}. Score on Culture, Salary, Growth, Stability, Work-Life Balance (1-5 each)."
        ),
        expected_output="Table format: Company | Culture | Salary | Growth | Stability | WLB (scores /5).",
        agent=culture,
        async_execution=True,
    )

    # Sequential tasks
    t_analyst = Task(
        description=(
            "Synthesize the resume audit, job market data, and culture analysis into a unified career brief. "
            "Identify the strongest opportunities and the most critical actions."
        ),
        expected_output="Unified career analysis with key findings and prioritized recommendations.",
        agent=analyst,
        context=[t_resume, t_job_research, t_culture],
    )
    t_offer = Task(
        description=(
            f"Rank the job opportunities based on the user's priority: {priority}. "
            "Build a comparison showing why each role is suggested."
        ),
        expected_output="Ranked list of job opportunities, each with: title, company, salary, link, one-line reason.",
        agent=offer,
        context=[t_job_research, t_analyst],
    )
    t_report = Task(
        description=(
            "Compile ALL findings into the final career report using EXACTLY this structure:\n\n"
            "PROFILE SUMMARY\n• Current role / Experience / Key strengths\n\n"
            "RESUME GAP ANALYSIS\n• Missing skills: ...\n• Weak sections: ...\n• Keywords to add: ...\n• Top rewrite suggestion: ...\n\n"
            "LIVE MARKET SNAPSHOT\n• Salary range for desired role: ...\n• Market demand: High / Medium / Low\n• Top skills employers want: ...\n\n"
            "JOB OPPORTUNITIES — 5 to 15 positions\n"
            "For each: Number. Job Title\\n   Company | Location | Salary Range\\n   Apply: [link]\\n   Why suggested: one line reason\n\n"
            "COMPANY SCORECARDS\nCompany | Culture | Salary | Growth | Stability | WLB (table, scores out of 5)\n\n"
            "ACTION PLAN\n• Next 30 days: ...\n• Next 3 months: ...\n• Next 6 months: ...\n\n"
            "Keep it scannable. Bullets over paragraphs."
        ),
        expected_output="Complete structured career report following the exact template.",
        agent=report,
        context=[t_resume, t_job_research, t_culture, t_analyst, t_offer],
    )

    crew = Crew(
        agents=[resume_agt, job_research, culture, analyst, offer, report],
        tasks=[t_resume, t_job_research, t_culture, t_analyst, t_offer, t_report],
        process=Process.sequential,
        verbose=config.CREW_VERBOSE,
    )

    result = crew.kickoff()
    return str(result)


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION RERUN — COUNTER QUESTION
# ═══════════════════════════════════════════════════════════════════════════════

def rerun_section(module: str, agent_key: str, inputs: dict, original_report: str, question: str) -> str:
    """Rerun a single agent to update one section of the report."""
    context_note = f"Original report context:\n{original_report[:3000]}\n\nUser's follow-up question: {question}"

    agent_map = {
        # Module 1
        "research":    (_m1_research_agent, "Re-research this aspect and provide updated findings."),
        "competitor":  (_m1_competitor_agent, "Re-analyse competitors based on the user's question."),
        "geopolitical":(_m1_geopolitical_agent, "Re-assess geopolitical risks based on the user's question."),
        "trend":       (_m1_trend_agent, "Re-analyse trends based on the user's question."),
        "swot":        (_m1_swot_agent, "Redo the SWOT analysis based on the user's feedback."),
        "report":      (_m1_report_agent, "Revise the requested sections of the report."),
        # Module 2
        "resume":      (_m2_resume_agent, "Re-audit the resume based on the user's question."),
        "job_research":(_m2_job_research_agent, "Re-search jobs based on the user's feedback."),
        "culture":     (_m2_culture_agent, "Re-score companies based on the user's feedback."),
        "analyst":     (_m2_analyst_agent, "Revise the career analysis based on the user's feedback."),
    }

    if agent_key not in agent_map:
        return "Could not identify the right section to update. Please try rephrasing your question."

    agent_fn, instruction = agent_map[agent_key]
    agent = agent_fn()

    task = Task(
        description=f"{instruction}\n\n{context_note}",
        expected_output="Updated section content in the same structured format. Bullets, concise.",
        agent=agent,
    )

    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=config.CREW_VERBOSE,
    )

    result = crew.kickoff()
    return str(result)
