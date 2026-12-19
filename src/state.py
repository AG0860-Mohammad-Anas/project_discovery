from typing import TypedDict

class MatchmakerState(TypedDict):
    profile:dict
    clarifying_questions:list[str]
    user_answer:str
    company_research:str
    draft_blueprints:list[dict]
    critic_feedback:str
    revision_count:int
    final_markdown:str
    output_path:str