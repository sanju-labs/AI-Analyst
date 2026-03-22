"""
IntelliSync — AI Business & Career Intelligence Platform
─────────────────────────────────────────────────────────
Streamlit UI: Landing → Intake Chat → Analysis → Output → Counter Question
"""

import streamlit as st
import config
import utils
import engine

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Persona",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Hide sidebar completely */
    [data-testid="stSidebar"] { display: none; }
    /* Landing buttons */
    .landing-btn {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid #0f3460;
        border-radius: 16px;
        padding: 48px 32px;
        text-align: center;
        cursor: pointer;
        transition: all 0.3s ease;
        color: #e0e0e0;
    }
    .landing-btn:hover {
        border-color: #00d4ff;
        box-shadow: 0 0 20px rgba(0, 212, 255, 0.15);
        transform: translateY(-2px);
    }
    .landing-btn h2 { color: #00d4ff; margin-bottom: 8px; font-size: 1.5rem; }
    .landing-btn p { color: #a0a0b0; font-size: 0.95rem; }
    /* Report styling */
    .report-section {
        background: #0e1117;
        border: 1px solid #262730;
        border-radius: 8px;
        padding: 20px;
        margin-bottom: 12px;
        font-family: 'SF Mono', 'Fira Code', monospace;
        font-size: 0.9rem;
        line-height: 1.6;
        white-space: pre-wrap;
    }
    /* LinkedIn card */
    .linkedin-card {
        background: #0a66c2;
        border-radius: 10px;
        padding: 16px 20px;
        color: white;
        text-align: center;
        cursor: pointer;
        transition: opacity 0.2s;
        font-weight: 600;
    }
    .linkedin-card:hover { opacity: 0.85; }
    /* Reduce padding */
    .block-container { padding-top: 2rem; }
    /* Chat area */
    [data-testid="stChatMessage"] { max-width: 100%; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SESSION STATE INIT
# ═══════════════════════════════════════════════════════════════════════════════

def init_state():
    defaults = {
        "screen": "landing",        # landing | session
        "module": None,              # module1 | module2
        "q_index": 0,               # current question index
        "answers": {},              # intake answers
        "messages": [],             # chat history
        "confirmed": False,         # intake confirmed
        "running": False,           # pipeline running
        "report": None,             # final report text
        "counter_used": False,      # counter question used
        "resume_file": None,        # uploaded resume
        "resume_text": "",          # parsed resume text
        "linkedin_titles": [],      # 3 generated titles
        "linkedin_post": None,      # generated post
        "summary": None,            # intake summary
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ═══════════════════════════════════════════════════════════════════════════════
# API KEY VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

def check_keys() -> bool:
    missing = []
    if not config.OPENAI_API_KEY:
        missing.append("OPENAI_API_KEY")
    if not config.TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    if missing:
        st.error(f"Missing API keys: {', '.join(missing)}. Set them in .env (local) or Streamlit secrets (cloud).")
        return False
    return True


# ═══════════════════════════════════════════════════════════════════════════════
# SCREEN 1 — LANDING
# ═══════════════════════════════════════════════════════════════════════════════

def show_landing():
    st.markdown("<h1 style='text-align:center; margin-bottom:4px;'>🔍 IntelliSync</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#a0a0b0; margin-bottom:40px;'>AI-Powered Business & Career Intelligence</p>", unsafe_allow_html=True)

    col1, spacer, col2 = st.columns([1, 0.15, 1])

    with col1:
        if st.button("🏢  Company Analysis", key="btn_m1", use_container_width=True, type="primary"):
            st.session_state.screen = "session"
            st.session_state.module = "module1"
            _start_intake()
            st.rerun()
        st.caption("Market research • Competitors • Geopolitical risks • SWOT • Forecasts")

    with col2:
        if st.button("💼  Job & Career Intelligence", key="btn_m2", use_container_width=True, type="primary"):
            st.session_state.screen = "session"
            st.session_state.module = "module2"
            _start_intake()
            st.rerun()
        st.caption("Resume audit • Job search • Salary data • Culture scores • LinkedIn posts")


def _start_intake():
    """Initialise the intake conversation."""
    module = st.session_state.module
    if module == "module1":
        greeting = "Let's build your company intelligence report. I'll ask a few questions — one at a time."
    else:
        greeting = "Let's build your career intelligence report. I'll ask a few questions — one at a time."
    st.session_state.messages = [{"role": "assistant", "content": greeting}]
    st.session_state.q_index = 0
    st.session_state.answers = {}
    st.session_state.confirmed = False
    st.session_state.report = None
    st.session_state.counter_used = False
    st.session_state.linkedin_titles = []
    st.session_state.linkedin_post = None
    st.session_state.summary = None
    _ask_next_question()


def _get_questions():
    if st.session_state.module == "module1":
        return config.MODULE1_QUESTIONS
    return config.MODULE2_QUESTIONS


def _ask_next_question():
    """Append the next intake question to the chat."""
    questions = _get_questions()
    idx = st.session_state.q_index
    if idx < len(questions):
        key, text = questions[idx]
        if text != "__UPLOAD__":
            st.session_state.messages.append({"role": "assistant", "content": text})


# ═══════════════════════════════════════════════════════════════════════════════
# SCREEN 2 — ACTIVE SESSION
# ═══════════════════════════════════════════════════════════════════════════════

def show_session():
    # Header with back button
    hcol1, hcol2 = st.columns([6, 1])
    with hcol1:
        module_name = "Company Analysis" if st.session_state.module == "module1" else "Job & Career Intelligence"
        st.markdown(f"### 🔍 IntelliSync — {module_name}")
    with hcol2:
        if st.button("← Back", key="back"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    # Two-column layout
    if st.session_state.report:
        chat_col, output_col = st.columns([1, 1.4])
    else:
        chat_col, output_col = st.columns([1.4, 1])

    # ── Left: Chat ──────────────────────────────────────────────────────────
    with chat_col:
        _render_chat()
        _handle_input()

    # ── Right: Output ───────────────────────────────────────────────────────
    with output_col:
        if st.session_state.report:
            _render_report()
        elif st.session_state.running:
            st.info("⏳ Analysis in progress... This may take 1–3 minutes.")
            with st.status("Running AI agents...", expanded=True) as status:
                st.write("🔍 Researching..." if st.session_state.module == "module1" else "📄 Analysing resume & market...")
                st.write("🤖 Agents working in parallel...")
                st.write("📊 Compiling report...")
                _run_pipeline()
                status.update(label="✅ Analysis complete!", state="complete")
            st.rerun()
        else:
            st.markdown("*Your report will appear here once the analysis is complete.*")


# ═══════════════════════════════════════════════════════════════════════════════
# CHAT RENDERING & INPUT
# ═══════════════════════════════════════════════════════════════════════════════

def _render_chat():
    """Render chat messages."""
    chat_container = st.container(height=450)
    with chat_container:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])


def _handle_input():
    """Handle user input — intake answers, confirmation, and counter questions."""
    questions = _get_questions()
    idx = st.session_state.q_index

    # ── Resume upload phase ─────────────────────────────────────────────────
    if (not st.session_state.confirmed
        and idx < len(questions)
        and questions[idx][1] == "__UPLOAD__"):

        uploaded = st.file_uploader(
            "📎 Upload your resume (PDF or DOCX only)",
            type=["pdf", "docx"],
            key="resume_uploader",
        )
        if uploaded:
            ok, msg = utils.validate_upload(uploaded)
            if ok:
                try:
                    text = utils.parse_resume(uploaded)
                    st.session_state.resume_text = text
                    st.session_state.answers["resume"] = f"✓ {uploaded.name}"
                    st.session_state.messages.append(
                        {"role": "user", "content": f"📎 Uploaded: {uploaded.name}"}
                    )
                    st.session_state.messages.append(
                        {"role": "assistant", "content": f"Got it — parsed {uploaded.name} successfully."}
                    )
                    st.session_state.q_index += 1
                    _ask_next_question()
                    st.rerun()
                except Exception as e:
                    st.error(f"Error parsing file: {e}")
            else:
                st.error(msg)
        return

    # ── Confirmation phase ──────────────────────────────────────────────────
    if (not st.session_state.confirmed
        and idx >= len(questions)
        and st.session_state.summary):

        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Confirm & Analyse", use_container_width=True, type="primary"):
                st.session_state.confirmed = True
                st.session_state.running = True
                st.session_state.messages.append({"role": "user", "content": "Confirmed ✅"})
                st.session_state.messages.append({"role": "assistant", "content": "Starting analysis... This will take 1–3 minutes."})
                st.rerun()
        with col_no:
            if st.button("🔄 Start Over", use_container_width=True):
                for k in list(st.session_state.keys()):
                    del st.session_state[k]
                st.rerun()
        return

    # ── Counter question phase ──────────────────────────────────────────────
    if st.session_state.report and not st.session_state.counter_used:
        question = st.chat_input("Not satisfied? Ask a follow-up question here...")
        if question:
            st.session_state.counter_used = True
            st.session_state.messages.append({"role": "user", "content": question})
            st.session_state.messages.append({"role": "assistant", "content": "Looking into that — updating the relevant section..."})

            agent_key = utils.identify_section(question, st.session_state.module)
            if agent_key:
                with st.spinner("Updating section..."):
                    updated = engine.rerun_section(
                        module=st.session_state.module,
                        agent_key=agent_key,
                        inputs=st.session_state.answers,
                        original_report=st.session_state.report,
                        question=question,
                    )
                st.session_state.messages.append({"role": "assistant", "content": "Updated! Check the report on the right. Here's what changed:"})
                st.session_state.report += f"\n\n─── UPDATED SECTION ───\n{updated}"
            else:
                st.session_state.messages.append({"role": "assistant", "content": "I couldn't identify a specific section. Here's my best response based on the full report."})
            st.rerun()
        return

    # ── Normal intake Q&A ───────────────────────────────────────────────────
    if not st.session_state.confirmed and idx < len(questions):
        answer = st.chat_input("Your answer...")
        if answer:
            key, _ = questions[idx]
            st.session_state.answers[key] = answer
            st.session_state.messages.append({"role": "user", "content": answer})
            st.session_state.q_index += 1

            # If all questions done → generate summary
            if st.session_state.q_index >= len(questions):
                with st.spinner("Preparing summary..."):
                    summary = utils.generate_intake_summary(
                        st.session_state.answers,
                        st.session_state.module,
                    )
                st.session_state.summary = summary
                st.session_state.messages.append(
                    {"role": "assistant", "content": f"Here's what I've gathered:\n\n{summary}\n\nReady to proceed?"}
                )
            else:
                _ask_next_question()
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# PIPELINE EXECUTION
# ═══════════════════════════════════════════════════════════════════════════════

def _run_pipeline():
    """Execute the appropriate module's CrewAI pipeline."""
    try:
        if st.session_state.module == "module1":
            report = engine.run_module1(st.session_state.answers)
        else:
            inputs = {**st.session_state.answers, "resume_text": st.session_state.resume_text}
            report = engine.run_module2(inputs)

        st.session_state.report = report
        st.session_state.running = False
        st.session_state.messages.append({"role": "assistant", "content": "✅ Analysis complete! See the report on the right."})

        # Generate LinkedIn titles for Module 2
        if st.session_state.module == "module2":
            st.session_state.linkedin_titles = utils.generate_linkedin_titles(report)

    except Exception as e:
        st.session_state.running = False
        st.session_state.messages.append({"role": "assistant", "content": f"⚠️ An error occurred: {str(e)}"})


# ═══════════════════════════════════════════════════════════════════════════════
# REPORT DISPLAY
# ═══════════════════════════════════════════════════════════════════════════════

def _render_report():
    """Render the final report and LinkedIn section."""
    st.markdown("#### 📊 Intelligence Report")
    st.markdown(f'<div class="report-section">{st.session_state.report}</div>', unsafe_allow_html=True)

    # Download button
    st.download_button(
        label="📥 Download Report",
        data=st.session_state.report,
        file_name=f"intellisync_{'company' if st.session_state.module == 'module1' else 'career'}_report.txt",
        mime="text/plain",
    )

    # LinkedIn section (Module 2 only)
    if st.session_state.module == "module2" and st.session_state.linkedin_titles:
        st.markdown("---")
        st.markdown("#### 💼 LinkedIn Post Generator")
        st.caption("Pick a title — we'll generate a post for you.")

        cols = st.columns(len(st.session_state.linkedin_titles))
        for i, title in enumerate(st.session_state.linkedin_titles):
            with cols[i]:
                if st.button(title, key=f"li_title_{i}", use_container_width=True):
                    with st.spinner("Writing your post..."):
                        post = utils.generate_linkedin_post(title, st.session_state.report)
                    st.session_state.linkedin_post = post
                    st.rerun()

        if st.session_state.linkedin_post:
            st.markdown("---")
            st.markdown(f"**Your LinkedIn Post:**")
            st.text_area(
                "Post content",
                value=st.session_state.linkedin_post,
                height=200,
                label_visibility="collapsed",
            )
            pcol1, pcol2 = st.columns(2)
            with pcol1:
                st.download_button(
                    "💾 Save Post",
                    data=st.session_state.linkedin_post,
                    file_name="linkedin_post.txt",
                    mime="text/plain",
                )
            with pcol2:
                if st.button("🗑️ Discard", key="discard_post"):
                    st.session_state.linkedin_post = None
                    st.rerun()

    # Counter question hint
    if not st.session_state.counter_used:
        st.caption("💡 Not satisfied with a section? Use the chat on the left to ask a follow-up.")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    if not check_keys():
        st.stop()

    if st.session_state.screen == "landing":
        show_landing()
    else:
        show_session()


if __name__ == "__main__":
    main()
