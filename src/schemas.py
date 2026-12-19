from typing import Literal
from pydantic import BaseModel, Field

class CandidateProfile(BaseModel):
    experience : str
    designation: str
    target_company:str
    severity: Literal["low", "medium", "high"]
    current_skills:list[str] = Field(default_factory=list)
    extra_notes:str | None = None

class ProjectBlueprint(BaseModel):
    title:str
    target_company:str
    problem_statement:str
    suggested_stack:list[str] = Field(default_factory=list)
    mvp_checklist:list[str] = Field(default_factory=list)
    high_severity_scope:list[str] = Field(default_factory=list)
    resume_bullet:str

class ProjectBlueprintList(BaseModel):
    projects: list[ProjectBlueprint] = Field(min_length=3,max_length=3)

class ClarifyingQuestions(BaseModel):
    questions: list[str] = Field(min_length=3, max_length=3)


class CriticVerdict(BaseModel):
    passed:bool
    feedback:str