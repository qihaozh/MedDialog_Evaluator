from src.io_utils import format_dialogue_text
from src.data_models import Dialogue, DialogueTurn

def test_format_dialogue():
    d = Dialogue(
        case_id="1", persona="A", persona_display_name="A", disease="X", turn_count=1,
        turns=[DialogueTurn(round=1, doctor_utterance="Hi", patient_utterance="Hello")]
    )
    res = format_dialogue_text(d)
    assert "第1轮" in res
    assert "医生：Hi" in res