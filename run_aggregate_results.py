import yaml, os, argparse, glob, json
import pandas as pd
from tqdm import tqdm
from src.io_utils import load_json, save_json
from src.data_models import DialogueJudgeResult, RubricResult, UniversalDimensionScore, PersonaAdaptation
from src.scoring import compute_case_specific_score, compute_universal_score, compute_persona_score, compute_patient_persona_consistency_score, compute_total_score, compute_category_scores

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.yaml')
    args = parser.parse_args()
    config = yaml.safe_load(open(args.config, encoding='utf-8'))
    weights = config['scoring']['total_score_weights']
    num_dim = len(config['universal_dimensions'])
    
    # 获取输出配置，支持新的 judge_result_dir 和 report_dir
    res_dir = config.get('judge_result_dir', os.path.join(config.get('output_dir', 'outputs'), 'judge_results'))
    rep_dir = config.get('report_dir', os.path.join(config.get('output_dir', 'outputs'), 'reports'))
    
    os.makedirs(rep_dir, exist_ok=True)
    
    records = []
    missed_items = []
    for f in tqdm(glob.glob(os.path.join(res_dir, "*.json")), desc="Loading Results"):
        try:
            data = load_json(f)
            if 'parsed' not in data:
                continue

            parsed_data = data['parsed']
            
            # 1. Fix major_missed_items: ensure it's a list of strings
            if 'major_missed_items' in parsed_data and isinstance(parsed_data['major_missed_items'], list):
                new_missed = []
                for item in parsed_data['major_missed_items']:
                    if isinstance(item, dict):
                        # 如果是字典，提取 description 字段（之前旧脚本生成的格式）
                        new_missed.append(item.get('description', str(item)))
                    elif isinstance(item, str):
                        new_missed.append(item)
                    else:
                        new_missed.append(str(item))
                parsed_data['major_missed_items'] = new_missed

            # 2. Fix rubric_results: ensure 'evidence' and 'reason' are strings, not None, and fill missing category
            if 'rubric_results' in parsed_data and isinstance(parsed_data['rubric_results'], list):
                for r in parsed_data['rubric_results']:
                    if r.get('evidence') is None:
                        r['evidence'] = ""
                    if r.get('reason') is None:
                        r['reason'] = ""
                    if r.get('verdict') is None:
                        r['verdict'] = "Not Satisfied"
                    if r.get('score') is None:
                        r['score'] = 0
                    if r.get('category') is None:
                        r['category'] = "Unknown"

            # 3. Fix universal_dimension_scores: ensure strings, not None
            if 'universal_dimension_scores' in parsed_data and isinstance(parsed_data['universal_dimension_scores'], list):
                for u in parsed_data['universal_dimension_scores']:
                    if u.get('evidence') is None:
                        u['evidence'] = ""
                    if u.get('reason') is None:
                        u['reason'] = ""

            parsed = DialogueJudgeResult(**parsed_data)
        except Exception as e:
            print(f"Skipping {f} due to validation error: {e}")
            continue
        
        c_score = compute_case_specific_score(parsed.rubric_results)
        u_score = compute_universal_score(parsed.universal_dimension_scores, num_dim)
        p_score = compute_persona_score(parsed.persona_adaptation)
        ppc_score = compute_patient_persona_consistency_score(parsed.patient_persona_consistency) if hasattr(parsed, 'patient_persona_consistency') and parsed.patient_persona_consistency else None
        t_score = compute_total_score(c_score, u_score, p_score, ppc_score, weights)
        cat_scores = compute_category_scores(parsed.rubric_results)
        
        for m in parsed.major_missed_items:
            missed_items.append({
                "disease": parsed.disease, "rubric_id": "Unknown", 
                "description": m, "importance": 0
            })
            
        records.append({
            "dialogue_id": parsed.dialogue_id, "case_id": parsed.case_id,
            "disease": parsed.disease, "persona": parsed.persona,
            "turn_count": len(parsed.universal_dimension_scores), # rough prox
            "case_specific_rubric_score": c_score, "universal_structure_score": u_score,
            "persona_adaptation_score": p_score, "patient_persona_consistency_score": ppc_score,
            "total_score": t_score,
            "category_scores_json": json.dumps(cat_scores, ensure_ascii=False),
            "major_missed_items_json": json.dumps(parsed.major_missed_items, ensure_ascii=False),
            "judge_confidence": parsed.judge_confidence
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(rep_dir, "dialogue_scores.csv"), index=False)
    
    # Reports
    by_persona = df.groupby('persona').agg(
        n=('dialogue_id', 'count'),
        mean_total_score=('total_score', 'mean'),
        mean_case_specific_score=('case_specific_rubric_score', 'mean'),
        mean_universal_score=('universal_structure_score', 'mean'),
        mean_persona_adaptation_score=('persona_adaptation_score', 'mean'),
        mean_patient_persona_consistency_score=('patient_persona_consistency_score', 'mean'),
        mean_judge_confidence=('judge_confidence', 'mean')
    ).reset_index()
    by_persona.to_csv(os.path.join(rep_dir, "by_persona.csv"), index=False)
    
    by_disease = df.groupby('disease').agg(
        n=('dialogue_id', 'count'),
        mean_total_score=('total_score', 'mean'),
        mean_case_specific_score=('case_specific_rubric_score', 'mean'),
        mean_universal_score=('universal_structure_score', 'mean'),
        mean_persona_adaptation_score=('persona_adaptation_score', 'mean'),
        mean_patient_persona_consistency_score=('patient_persona_consistency_score', 'mean')
    ).reset_index()
    by_disease.to_csv(os.path.join(rep_dir, "by_disease.csv"), index=False)
    
    if missed_items:
        mdf = pd.DataFrame(missed_items)
        mtop = mdf.groupby(['disease', 'rubric_id', 'description', 'importance']).size().reset_index(name='missed_count')
        mtop = mtop.sort_values(by=['disease', 'missed_count'], ascending=[True, False])
        mtop.to_csv(os.path.join(rep_dir, "missed_items_top.csv"), index=False)
        
    print(f"Aggregation complete. Total {len(df)} records processed.")

if __name__ == "__main__":
    run()