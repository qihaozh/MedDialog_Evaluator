import json
import os
from .data_models import Dialogue

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(obj, path):
    ensure_dir(os.path.dirname(path))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def load_dialogues(path) -> list[Dialogue]:
    raw = load_json(path)
    
    dialogues = []
    for kwargs in raw:
        if 'dialogue_id' not in kwargs or not kwargs['dialogue_id']:
            kwargs['dialogue_id'] = f"{kwargs['case_id']}__{kwargs['persona']}"
        dialogues.append(Dialogue(**kwargs))
    return dialogues

def format_dialogue_text(dialogue: Dialogue) -> str:
    lines = []
    for t in dialogue.turns:
        lines.append(f"第{t.round}轮")
        lines.append(f"医生：{t.doctor_utterance}")
        lines.append(f"患者：{t.patient_utterance}")
        lines.append("")
    return "\n".join(lines).strip()