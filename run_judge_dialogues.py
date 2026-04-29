import yaml, os, argparse, json
from tqdm import tqdm
from src.io_utils import load_dialogues, save_json, load_json, format_dialogue_text, ensure_dir
from src.llm_client import LLMClient
from src.validators import extract_json_from_text, validate_judge_result
from src.prompt_templates import JUDGE_PROMPT

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--max-dialogues', type=int, default=None, help="Number of dialogues to judge")
    args = parser.parse_args()
    config = yaml.safe_load(open(args.config, encoding='utf-8'))
    
    dialogues = load_dialogues(config['input_path'])
    client = LLMClient(config['llm'])
    out_dir = os.path.join(config['output_dir'], 'judge_results')
    err_path = os.path.join(config['output_dir'], 'reports', 'errors.json')
    os.makedirs(out_dir, exist_ok=True)
    
    max_dialogues = args.max_dialogues
    if max_dialogues is not None:
        dialogues = dialogues[:max_dialogues]
    
    success = 0; fail = 0; skipped = 0
    for d in tqdm(dialogues, desc="Judging Dialogues"):
        out_path = os.path.join(out_dir, f"{d.dialogue_id}.json")
        if os.path.exists(out_path) and not config['judge'].get('overwrite', False):
            skipped += 1
            continue
            
        rubrics_path = os.path.join(config['output_dir'], 'rubrics', f"{d.case_id}.json")
        if not os.path.exists(rubrics_path):
            print(f"Rubrics not found for {d.case_id}, skipping {d.dialogue_id}")
            fail += 1
            continue
            
        rubrics = load_json(rubrics_path)
        d_text = format_dialogue_text(d)
        uv_dims = "\n".join([f"{i+1}. {x}" for i,x in enumerate(config['universal_dimensions'])])
        
        prompt = JUDGE_PROMPT.format(
            case_id=d.case_id, faculty=d.faculty, disease=d.disease,
            persona_display_name=d.persona_display_name, turn_count=d.turn_count,
            dialogue_id=d.dialogue_id, persona=d.persona, dialogue_text=d_text,
            case_specific_rubrics_json=json.dumps(rubrics, ensure_ascii=False),
            universal_dimensions_json=uv_dims
        )
        
        try:
            raw = client.call_llm(prompt)
            parsed = extract_json_from_text(raw)
            parsed = validate_judge_result(parsed, rubrics)
            save_json({"raw_response": raw, "parsed": parsed}, out_path)
            success += 1
        except Exception as e:
            import traceback
            ensure_dir(os.path.dirname(err_path))
            err_msg = traceback.format_exc()
            print(f"Failed {d.dialogue_id}: {e}")
            raw_output = locals().get('raw', '')
            
            existing_errors = []
            if os.path.exists(err_path):
                try:
                    existing_errors = load_json(err_path)
                except:
                    pass
            existing_errors.append({"dialogue_id": d.dialogue_id, "error": str(e), "traceback": err_msg, "raw": raw_output})
            save_json(existing_errors, err_path)
            
            fail += 1

    print(f"Judge: Total={len(dialogues)}, Success={success}, Fail={fail}, Skipped={skipped}")

if __name__ == "__main__":
    run()