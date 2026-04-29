from pydantic import BaseModel, Field
from typing import List, Optional

class DialogueTurn(BaseModel):
    round: int
    doctor_utterance: str
    patient_utterance: str
    doctor_acts: Optional[str] = None
    patient_acts: Optional[str] = None
    patient_state: Optional[str] = None

class Dialogue(BaseModel):
    dialogue_id: Optional[str] = None
    case_id: str
    persona: str
    persona_display_name: str
    faculty: Optional[str] = None
    disease: str
    seed_description: Optional[str] = None
    seed_diagnosis: Optional[str] = None
    seed_prescription: Optional[str] = None
    turn_count: int
    turns: List[DialogueTurn]

class CaseInfo(BaseModel):
    case_id: str
    faculty: Optional[str] = None
    disease: str
    seed_description: Optional[str] = None
    seed_diagnosis: Optional[str] = None
    seed_prescription: Optional[str] = None

class Rubric(BaseModel):
    rubric_id: str
    category: str
    description: str
    importance: int # 1 to 3
    rationale: Optional[str] = None

class RubricResult(BaseModel):
    rubric_id: str
    category: str
    importance: int
    verdict: str # "Satisfied" or "Not Satisfied"
    score: int # 0 or 1
    evidence: str
    reason: str
    confidence: float

class UniversalDimensionScore(BaseModel):
    dimension: str
    score: int # 0 to 2
    evidence: str
    reason: str

class PersonaAdaptation(BaseModel):
    score: int # 0 to 5
    evidence: str
    reason: str

class PatientPersonaConsistency(BaseModel):
    score: int # 0 to 5
    evidence: str
    reason: str

class MissedItem(BaseModel):
    rubric_id: str
    description: str
    importance: int

class DialogueJudgeResult(BaseModel):
    case_id: str
    dialogue_id: str
    disease: str
    persona: str
    rubric_results: List[RubricResult]
    universal_dimension_scores: List[UniversalDimensionScore]
    persona_adaptation: PersonaAdaptation
    patient_persona_consistency: PatientPersonaConsistency
    major_missed_items: List[MissedItem]
    strengths: List[str]
    weaknesses: List[str]
    judge_confidence: float