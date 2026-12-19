from pathlib import Path
import sys
from uuid import uuid4

import streamlit as st
from langgraph.types import Command

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.graphs import build_graph
from src.schemas import CandidateProfile

st.set_page_config(
    page_title="Project Discovery",
    page_icon="🧭",
    layout="wide",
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
    if "company_research" not in st.session_state:
        st.session_state.company_research = ""
    if "final_result" not in st.session_state:
        st.session_state.final_result = None


def reset_session() -> None:
    st.session_state.graph = build_graph()
    st.session_state.stage = "idle"
    st.session_state.thread_id = str(uuid4())
    st.session_state.questions = []
    st.session_state.company_research = ""
    st.session_state.final_result = None


init_session()

st.title("Project Discovery")
st.caption("Generate, critique, and export tailored engineering portfolio blueprints.")

with st.sidebar:
    st.header("Candidate Profile")
    with st.form("profile_form"):
        target_company = st.text_input("Target Company", value="Google")
        designation = st.text_input("Target Role / Designation", value="Software Engineer")
        experience = st.text_input("Experience Level", value="0-1 years / 2026 grad")
        severity = st.selectbox("Severity", options=["high", "medium", "low"], index=0)
        skills_raw = st.text_input(
            "Current Skills (comma-separated)",
            value="Python, Java, Spring Boot, LangGraph",
        )
        extra_notes = st.text_area("Extra Notes (optional)", value="")
        submitted = st.form_submit_button("Start Discovery", use_container_width=True, type="primary")

    if st.button("Reset Session", use_container_width=True):
        reset_session()
        st.rerun()

if submitted:
    skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
    profile = CandidateProfile(
        experience=experience.strip() or "0-1 years",
        designation=designation.strip() or "Software Engineer",
        target_company=target_company.strip() or "Google",
        severity=severity,
        current_skills=skills,
        extra_notes=extra_notes.strip() or None,
    )

    st.session_state.graph = build_graph()
    st.session_state.thread_id = str(uuid4())
    st.session_state.final_result = None
    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    with st.spinner(f"Researching {profile.target_company} and preparing clarifying questions..."):
        try:
            first_result = st.session_state.graph.invoke(
                {"profile": profile.model_dump(), "revision_count": 0},
                config=config,
            )
            st.session_state.questions = first_result["__interrupt__"][0].value["questions"]
            st.session_state.company_research = first_result.get("company_research", "")
            st.session_state.stage = "clarify"
            st.rerun()
        except Exception as exc:
            st.error(f"Failed to start discovery: {exc}")

if st.session_state.stage == "idle":
    st.info(
        "Fill in your **Candidate Profile** in the sidebar and click **Start Discovery** to begin.\n\n"
        "The workflow will:\n"
        "1. Research your target company's engineering expectations.\n"
        "2. Ask 3 tailored clarifying questions.\n"
        "3. Draft and critique 3 high-signal project blueprints.\n"
        "4. Export the final report as Markdown."
    )

elif st.session_state.stage == "clarify":
    if st.session_state.company_research:
        with st.expander("Company & Role Research", expanded=False):
            st.markdown(st.session_state.company_research)

    st.subheader("Clarifying Questions")
    with st.form("clarify_form"):
        answers: list[str] = []
        for i, question in enumerate(st.session_state.questions, start=1):
            st.markdown(f"**{i}. {question}**")
            ans = st.text_area(
                f"Answer {i}",
                key=f"answer_{st.session_state.thread_id}_{i}",
                label_visibility="collapsed",
                placeholder="Enter your answer...",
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
            st.warning("Please answer all 3 questions before continuing.")
        else:
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Drafting and reviewing 3 project blueprints (this may take a moment)..."):
                try:
                    final_result = st.session_state.graph.invoke(
                        Command(resume=answers),
                        config=config,
                    )
                    st.session_state.final_result = final_result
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
        with st.expander("Company & Role Research", expanded=False):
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
