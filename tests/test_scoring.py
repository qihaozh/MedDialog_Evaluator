from src.scoring import compute_case_specific_score, compute_total_score
from src.data_models import RubricResult

def test_case_specific_score():
    r1 = RubricResult(rubric_id="1", category="C", importance=2, verdict="Satisfied", score=1, evidence="", reason="", confidence=1.0)
    r2 = RubricResult(rubric_id="2", category="C", importance=3, verdict="Not Satisfied", score=0, evidence="", reason="", confidence=1.0)
    assert compute_case_specific_score([r1, r2]) == 2.0 / 5.0
    
def test_total_score():
    t = compute_total_score(1.0, 1.0, 1.0, {'case_specific': 0.5, 'universal': 0.3, 'persona': 0.2})
    assert t == 1.0