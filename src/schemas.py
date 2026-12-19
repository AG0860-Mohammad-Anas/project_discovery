from typing import Literal
from pydantic import BaseModel, Field, field_validator

class CandidateProfile(BaseModel):
    experience : str
    designation: str
    target_company: str | None = None
    severity: Literal["low", "medium", "high"]
    current_skills:list[str] = Field(default_factory=list)
    extra_notes:str | None = None

    @field_validator("experience", "designation")
    @classmethod
    def must_contain_meaningful_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2 or not any(ch.isalpha() for ch in cleaned):
            raise ValueError("Must be a meaningful text value (at least 2 characters with letters).")
        return cleaned

    @field_validator("target_company")
    @classmethod
    def normalize_optional_company(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("current_skills")
    @classmethod
    def clean_skills(cls, value: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in value:
            s = item.strip()
            if s and s.lower() not in seen:
                seen.add(s.lower())
                cleaned.append(s)
        return cleaned

class ProjectBlueprint(BaseModel):
    title:str
    target_company: str | None = None
    problem_statement:str
    suggested_stack:list[str] = Field(default_factory=list)
    mvp_checklist:list[str] = Field(default_factory=list)
    high_severity_scope:list[str] = Field(default_factory=list)
    resume_bullet:str
    ai_mentor_prompt:str

class ProjectBlueprintList(BaseModel):
    projects: list[ProjectBlueprint] = Field(min_length=3,max_length=3)

class ProfileValidation(BaseModel):
    is_valid: bool
    issues: list[str] = Field(default_factory=list)
    correction_notes: str = ""
    corrected_designation: str | None = None
    corrected_target_company: str | None = None
    corrected_experience: str | None = None


class ClarifyingQuestions(BaseModel):
    questions: list[str] = Field(min_length=3, max_length=3)


class AnswerEvaluation(BaseModel):
    is_clear: bool
    interpreted_summary: str
    feedback_to_user: str = ""
    follow_up_questions: list[str] = Field(default_factory=list)


class CriticVerdict(BaseModel):
    passed:bool
    feedback:str