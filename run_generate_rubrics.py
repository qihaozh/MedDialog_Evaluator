import yaml, os, argparse, json
from tqdm import tqdm
from src.io_utils import load_dialogues, save_json, load_json, ensure_dir
from src.data_models import CaseInfo
from src.llm_client import LLMClient
from src.validators import extract_json_from_text, validate_rubrics
from src.prompt_templates import RUBRIC_GENERATOR_PROMPT, RUBRIC_VERIFIER_PROMPT

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--max-cases', type=int, default=None, help="Number of cases to generate rubrics for")
    args = parser.parse_args()
    config = yaml.safe_load(open(args.config, encoding='utf-8'))
    
    dialogues = load_dialogues(config['input_path'])
    cases = {}
    for d in dialogues:
        if d.case_id not in cases:
            cases[d.case_id] = CaseInfo(
                case_id=d.case_id, faculty=d.faculty, disease=d.disease,
                seed_description=d.seed_description, seed_diagnosis=d.seed_diagnosis, 
                seed_prescription=d.seed_prescription
            )
    
    client = LLMClient(config['llm'])
    # 使用独立的 rubric_dir 配置
    out_dir = config.get('rubric_dir', os.path.join(config['output_dir'], 'rubrics'))
    os.makedirs(out_dir, exist_ok=True)
    
    max_cases = args.max_cases
    cases_items = list(cases.items())
    if max_cases is not None:
        cases_items = cases_items[:max_cases]
    
    success = 0; fail = 0; skipped = 0
    for cid, case_info in tqdm(cases_items, desc="Generating Rubrics"):
        out_path = os.path.join(out_dir, f"{cid}.json")
        if os.path.exists(out_path) and not config['rubric_generation'].get('overwrite', False):
            skipped += 1
            continue
        try:
            prompt = RUBRIC_GENERATOR_PROMPT.format(
                num_rubrics=config['rubric_generation']['num_rubrics'],
                **case_info.model_dump()
            )
            raw = client.call_llm(prompt)
            rubrics = extract_json_from_text(raw)
            
            # verify
            v_prompt = RUBRIC_VERIFIER_PROMPT.format(
                rubrics_json=json.dumps(rubrics, ensure_ascii=False),
                **case_info.model_dump()
            )
            raw_v = client.call_llm(v_prompt)
            rubrics_v = extract_json_from_text(raw_v)
            
            rubrics_final = validate_rubrics(rubrics_v)
            save_json(rubrics_final, out_path)
            success += 1
        except Exception as e:
            import traceback
            err_path = os.path.join(config['output_dir'], 'reports', 'errors_rubrics.json')
            ensure_dir(os.path.dirname(err_path))
            err_msg = traceback.format_exc()
            print(f"Failed {cid}: {e}")
            # Try to grab 'raw' and 'raw_v' if they exist in locals
            raw_output = locals().get('raw', '')
            raw_v_output = locals().get('raw_v', '')
            
            existing_errors = []
            if os.path.exists(err_path):
                try:
                    existing_errors = load_json(err_path)
                except:
                    pass
            existing_errors.append({"case_id": cid, "error": str(e), "traceback": err_msg, "raw": raw_output, "raw_v": raw_v_output})
            save_json(existing_errors, err_path)
            
            fail += 1
            
    print(f"Rubrics: Total={len(cases)}, Success={success}, Fail={fail}, Skipped={skipped}")

if __name__ == "__main__":
    run()