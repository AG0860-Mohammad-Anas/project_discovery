from pathlib import Path
import sys
from uuid import uuid4

from langgraph.types import Command
from pydantic import ValidationError
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.graphs import build_graph
from src.schemas import CandidateProfile

st.set_page_config(
    page_title="Project Discovery",
    page_icon="🧭",
    layout="centered",
)


def init_session() -> None:
    if "graph" not in st.session_state:
        st.session_state.graph = build_graph()
    if "stage" not in st.session_state:
        st.session_state.stage = "idle"
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid4())
    if "questions" not in st.session_state:
        st.session_state.questions = []
    if "clarify_round" not in st.session_state:
        st.session_state.clarify_round = 0
    if "clarify_feedback" not in st.session_state:
        st.session_state.clarify_feedback = ""
    if "profile_warnings" not in st.session_state:
        st.session_state.profile_warnings = []
    if "company_research" not in st.session_state:
        st.session_state.company_research = ""
    if "final_result" not in st.session_state:
        st.session_state.final_result = None


def reset_session() -> None:
    st.session_state.graph = build_graph()
    st.session_state.stage = "idle"
    st.session_state.thread_id = str(uuid4())
    st.session_state.questions = []
    st.session_state.clarify_round = 0
    st.session_state.clarify_feedback = ""
    st.session_state.profile_warnings = []
    st.session_state.company_research = ""
    st.session_state.final_result = None


init_session()

st.title("Project Discovery")
st.caption("Generate, critique, and export free-tier engineering portfolio blueprints.")

submitted = False
if st.session_state.stage == "idle":
    st.subheader("Candidate Profile")
    with st.form("profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            target_company = st.text_input(
                "Target Company (optional)",
                value="",
                placeholder="e.g., Google, Stripe, or leave blank",
                help="Optional. Leave blank to tailor projects purely to your target role.",
            )
            experience = st.text_input(
                "Experience Level",
                value="0-1 years / 2026 grad",
                placeholder="e.g., 0-1 years, 2026 grad, 3 years",
                help="Your current career stage or years of experience.",
            )
        with col2:
            designation = st.text_input(
                "Target Role / Designation",
                value="Software Engineer",
                placeholder="e.g., Backend Engineer, AI Engineer, Full-Stack",
                help="The job title you are targeting.",
            )
            severity = st.selectbox(
                "Severity",
                options=["high", "medium", "low"],
                index=0,
                help="How ambitious and production-rigorous the projects should be.",
            )

        skills_raw = st.text_input(
            "Current Skills (comma-separated)",
            value="Python, Java, Spring Boot, LangGraph",
            placeholder="e.g., Python, FastAPI, PostgreSQL, Docker",
            help="Technologies you already know or want to build with.",
        )
        extra_notes = st.text_area(
            "Extra Notes (optional)",
            value="",
            placeholder="e.g., Prefer distributed systems, have 10 hrs/week, want to avoid frontend",
        )
        submitted = st.form_submit_button("Start Discovery", use_container_width=True, type="primary")
else:
    if st.button("Start Over / New Profile"):
        reset_session()
        st.rerun()

if submitted:
    skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
    try:
        profile = CandidateProfile(
            experience=experience,
            designation=designation,
            target_company=target_company,
            severity=severity,
            current_skills=skills,
            extra_notes=extra_notes.strip() or None,
        )
    except ValidationError as exc:
        st.error(f"Please fix your profile inputs: {exc.errors()[0]['msg']}")
    else:
        st.session_state.graph = build_graph()
        st.session_state.thread_id = str(uuid4())
        st.session_state.final_result = None
        st.session_state.clarify_round = 0
        st.session_state.clarify_feedback = ""
        st.session_state.profile_warnings = []
        config = {"configurable": {"thread_id": st.session_state.thread_id}}

        target_label = profile.target_company or profile.designation
        with st.spinner(f"Validating profile, researching {target_label}, and preparing questions..."):
            try:
                first_result = st.session_state.graph.invoke(
                    {"profile": profile.model_dump(), "revision_count": 0, "clarify_attempts": 0},
                    config=config,
                )
                if first_result.get("profile_error"):
                    st.error(f"Please check your profile inputs: {first_result['profile_error']}")
                else:
                    payload = first_result["__interrupt__"][0].value
                    st.session_state.questions = payload["questions"]
                    st.session_state.clarify_feedback = payload.get("feedback", "")
                    st.session_state.profile_warnings = first_result.get("profile_warnings", [])
                    st.session_state.company_research = first_result.get("company_research", "")
                    st.session_state.stage = "clarify"
                    st.rerun()
            except Exception as exc:
                st.error(f"Failed to start discovery: {exc}")

if st.session_state.stage == "clarify":
    for warning in st.session_state.profile_warnings:
        st.info(f"**Profile Auto-Adjusted:** {warning}")

    if st.session_state.company_research:
        with st.expander("Role & Engineering Context", expanded=False):
            st.markdown(st.session_state.company_research)

    st.subheader("Clarifying Questions")
    if st.session_state.clarify_feedback:
        st.warning(f"**Please clarify:** {st.session_state.clarify_feedback}")

    with st.form("clarify_form"):
        answers: list[str] = []
        for i, question in enumerate(st.session_state.questions, start=1):
            st.markdown(f"**{i}. {question}**")
            ans = st.text_area(
                f"Answer {i}",
                key=f"answer_{st.session_state.thread_id}_{st.session_state.clarify_round}_{i}",
                label_visibility="collapsed",
                placeholder="Be specific (e.g., '6 weeks, ~10 hrs/week, focus on backend reliability')",
                height=80,
            )
            answers.append(ans.strip())

        resume_clicked = st.form_submit_button(
            "Generate Project Blueprints",
            use_container_width=True,
            type="primary",
        )

    if resume_clicked:
        if any(not a for a in answers):
            st.warning("Please answer all questions before continuing.")
        else:
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Evaluating answers and drafting free-tier project blueprints..."):
                try:
                    next_result = st.session_state.graph.invoke(
                        Command(resume=answers),
                        config=config,
                    )
                    if "__interrupt__" in next_result:
                        payload = next_result["__interrupt__"][0].value
                        st.session_state.questions = payload["questions"]
                        st.session_state.clarify_feedback = payload.get(
                            "feedback",
                            "Some answers were ambiguous. Please provide a bit more detail.",
                        )
                        st.session_state.clarify_round += 1
                        st.rerun()
                    else:
                        st.session_state.final_result = next_result
                        st.session_state.stage = "complete"
                        st.rerun()
                except Exception as exc:
                    st.error(f"Failed to generate blueprints: {exc}")

elif st.session_state.stage == "complete" and st.session_state.final_result:
    result = st.session_state.final_result
    critic_status = result.get("critic_feedback", "N/A")
    revisions = result.get("revision_count", 0)
    blueprints = result.get("draft_blueprints", [])
    markdown_text = result.get("final_markdown", "")
    output_path = result.get("output_path", "")

    for warning in result.get("profile_warnings", []):
        st.info(f"**Profile Auto-Adjusted:** {warning}")

    col1, col2, col3 = st.columns(3)
    col1.metric("Critic Status", "APPROVED" if critic_status == "APPROVED" else "NEEDS POLISH")
    col2.metric("Revisions", revisions)
    col3.metric("Blueprints", len(blueprints))

    if output_path:
        st.success(f"Saved Markdown report to `{output_path}`")

    if markdown_text:
        file_name = Path(output_path).name if output_path else "project_blueprints.md"
        st.download_button(
            label="Download Markdown Report",
            data=markdown_text,
            file_name=file_name,
            mime="text/markdown",
        )

    if result.get("company_research"):
        with st.expander("Role & Engineering Context", expanded=False):
            st.markdown(result["company_research"])

    if critic_status and critic_status != "APPROVED":
        with st.expander("Critic Notes (Final Pass)", expanded=True):
            st.markdown(critic_status)

    if blueprints:
        tabs = st.tabs([f"{i}. {bp['title']}" for i, bp in enumerate(blueprints, start=1)])
        for tab, bp in zip(tabs, blueprints):
            with tab:
                st.markdown(f"### {bp['title']}")
                st.markdown(f"**Problem Statement:** {bp['problem_statement']}")
                st.markdown(f"**Suggested Stack:** {', '.join(bp.get('suggested_stack', []))}")

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("#### MVP Checklist")
                    for item in bp.get("mvp_checklist", []):
                        st.markdown(f"- [ ] {item}")
                with c2:
                    st.markdown("#### High-Severity Scope")
                    for item in bp.get("high_severity_scope", []):
                        st.markdown(f"- {item}")

                st.info(f"**Resume Bullet:** {bp['resume_bullet']}")

                if bp.get("ai_mentor_prompt"):
                    st.markdown("#### Prompt for ChatGPT / Claude / Gemini")
                    st.code(bp["ai_mentor_prompt"], language="text")
