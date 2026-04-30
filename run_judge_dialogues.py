import yaml, os, argparse, json
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.io_utils import load_dialogues, save_json, load_json, format_dialogue_text, ensure_dir
from src.llm_client import LLMClient
from src.validators import extract_json_from_text, validate_judge_result
from src.prompt_templates import JUDGE_PROMPT

def process_dialogue(d, config, client, out_dir, err_path):
    out_path = os.path.join(out_dir, f"{d.dialogue_id}.json")
    if os.path.exists(out_path) and not config['judge'].get('overwrite', False):
        return "skipped"
        
    rubrics_path = os.path.join(config['output_dir'], 'rubrics', f"{d.case_id}.json")
    if not os.path.exists(rubrics_path):
        return f"fail: Rubrics not found for {d.case_id}"
        
    try:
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
        
        raw = client.call_llm(prompt)
        parsed = extract_json_from_text(raw)
        parsed = validate_judge_result(parsed, rubrics)

        # Fix major_missed_items if they are strings instead of objects
        if "major_missed_items" in parsed and isinstance(parsed["major_missed_items"], list):
            new_missed = []
            for item in parsed["major_missed_items"]:
                if isinstance(item, str):
                    new_missed.append({"rubric_id": "Unknown", "description": item, "importance": 0})
                else:
                    new_missed.append(item)
            parsed["major_missed_items"] = new_missed

        save_json({"raw_response": raw, "parsed": parsed}, out_path)
        return "success"
    except Exception as e:
        import traceback
        ensure_dir(os.path.dirname(err_path))
        err_msg = traceback.format_exc()
        raw_output = locals().get('raw', '')
        
        # Note: In concurrent environment, we should be careful with shared file access
        # However, for error logging, appending to a list and saving is common but not thread-safe.
        # We'll return the error info to be handled by the main thread.
        return {
            "status": "error",
            "dialogue_id": d.dialogue_id,
            "error_str": str(e),
            "traceback": err_msg,
            "raw": raw_output
        }

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--max-dialogues', type=int, default=None, help="Number of dialogues to judge")
    parser.add_argument('--workers', type=int, default=None, help="Number of parallel workers")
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
    
    num_workers = args.workers or config['judge'].get('parallel_workers', 5)
    
    success = 0; fail = 0; skipped = 0
    errors_to_save = []
    
    print(f"Starting judging with {num_workers} workers...")
    
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = {executor.submit(process_dialogue, d, config, client, out_dir, err_path): d for d in dialogues}
        
        for future in tqdm(as_completed(futures), total=len(futures), desc="Judging Dialogues"):
            result = future.result()
            if result == "success":
                success += 1
            elif result == "skipped":
                skipped += 1
            elif isinstance(result, str) and result.startswith("fail"):
                print(result)
                fail += 1
            elif isinstance(result, dict) and result.get("status") == "error":
                fail += 1
                errors_to_save.append({
                    "dialogue_id": result["dialogue_id"],
                    "error": result["error_str"],
                    "traceback": result["traceback"],
                    "raw": result["raw"]
                })

    if errors_to_save:
        existing_errors = []
        if os.path.exists(err_path):
            try:
                existing_errors = load_json(err_path)
            except:
                pass
        existing_errors.extend(errors_to_save)
        save_json(existing_errors, err_path)

    print(f"Judge: Total={len(dialogues)}, Success={success}, Fail={fail}, Skipped={skipped}")

if __name__ == "__main__":
    run()

if __name__ == "__main__":
    run()