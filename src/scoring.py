from typing import Optional, List, Dict
from .data_models import RubricResult, UniversalDimensionScore, PersonaAdaptation, PatientPersonaConsistency

def compute_case_specific_score(rubric_results: List[RubricResult]) -> Optional[float]:
    total_weight = sum([r.importance for r in rubric_results])
    if total_weight == 0: return None
    earned = sum([r.importance * r.score for r in rubric_results])
    return earned / total_weight

def compute_universal_score(universal_dimension_scores: List[UniversalDimensionScore], num_dimensions: int = 10) -> Optional[float]:
    if not universal_dimension_scores: return None
    earned = sum([s.score for s in universal_dimension_scores])
    return earned / (2 * num_dimensions)

def compute_persona_score(persona_adaptation: PersonaAdaptation) -> float:
    return persona_adaptation.score / 5.0

def compute_patient_persona_consistency_score(consistency: PatientPersonaConsistency) -> float:
    return consistency.score / 5.0

def compute_category_scores(rubric_results: List[RubricResult]) -> Dict[str, float]:
    cat_stats = {}
    for r in rubric_results:
        cat = r.category
        if cat not in cat_stats: cat_stats[cat] = {'earned': 0, 'total': 0}
        cat_stats[cat]['earned'] += r.score * r.importance
        cat_stats[cat]['total'] += r.importance
    return {k: (v['earned'] / v['total'] if v['total'] > 0 else 0) for k, v in cat_stats.items()}

def compute_total_score(case_score: Optional[float], universal_score: Optional[float], persona_score: Optional[float], patient_persona_consistency_score: Optional[float], weights: dict) -> float:
    scores = {'case_specific': case_score, 'universal': universal_score, 'persona': persona_score, 'patient_persona_consistency': patient_persona_consistency_score}
    total_val = 0
    total_weight = 0
    for k, v in scores.items():
        if v is not None:
            w = weights.get(k, 0)
            total_val += w * v
            total_weight += w
    return total_val / total_weight if total_weight > 0 else 0.0