from typing import TypedDict

class MatchmakerState(TypedDict):
    profile:dict
    profile_warnings:list[str]
    profile_error:str
    clarifying_questions:list[str]
    user_answer:str
    answer_summary:str
    clarify_feedback:str
    clarify_attempts:int
    company_research:str
    draft_blueprints:list[dict]
    critic_feedback:str
    revision_count:int
    final_markdown:str
    output_path:str