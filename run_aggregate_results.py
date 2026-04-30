import yaml, os, argparse, glob, json
import pandas as pd
from tqdm import tqdm
from src.io_utils import load_json, save_json
from src.data_models import DialogueJudgeResult, RubricResult, UniversalDimensionScore, PersonaAdaptation
from src.scoring import compute_case_specific_score, compute_universal_score, compute_persona_score, compute_total_score, compute_category_scores

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='config.yaml')
    args = parser.parse_args()
    config = yaml.safe_load(open(args.config, encoding='utf-8'))
    weights = config['scoring']['total_score_weights']
    num_dim = len(config['universal_dimensions'])
    
    res_dir = os.path.join(config['output_dir'], 'judge_results')
    rep_dir = os.path.join(config['output_dir'], 'reports')
    os.makedirs(rep_dir, exist_ok=True)
    
    records = []
    missed_items = []
    for f in tqdm(glob.glob(os.path.join(res_dir, "*.json")), desc="Loading Results"):
        try:
            data = load_json(f)
            if 'parsed' not in data:
                continue

            parsed_data = data['parsed']
            
            # Robust data cleaning for Pydantic validation
            
            # 1. Fix major_missed_items: convert Lst[str] to List[dict]
            if 'major_missed_items' in parsed_data and isinstance(parsed_data['major_missed_items'], list):
                new_missed = []
                for item in parsed_data['major_missed_items']:
                    if isinstance(item, str):
                        new_missed.append({"rubric_id": "Unknown", "description": item, "importance": 0})
                    else:
                        new_missed.append(item)
                parsed_data['major_missed_items'] = new_missed

            # 2. Fix rubric_results: ensure 'evidence' and 'reason' are strings, not None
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
        t_score = compute_total_score(c_score, u_score, p_score, weights)
        cat_scores = compute_category_scores(parsed.rubric_results)
        
        for m in parsed.major_missed_items:
            missed_items.append({
                "disease": parsed.disease, "rubric_id": m.rubric_id, 
                "description": m.description, "importance": m.importance
            })
            
        records.append({
            "dialogue_id": parsed.dialogue_id, "case_id": parsed.case_id,
            "disease": parsed.disease, "persona": parsed.persona,
            "turn_count": len(parsed.universal_dimension_scores), # rough prox
            "case_specific_rubric_score": c_score, "universal_structure_score": u_score,
            "persona_adaptation_score": p_score, "total_score": t_score,
            "category_scores_json": json.dumps(cat_scores, ensure_ascii=False),
            "major_missed_items_json": json.dumps([m.model_dump() for m in parsed.major_missed_items], ensure_ascii=False),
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
        mean_persona_score=('persona_adaptation_score', 'mean'),
        mean_judge_confidence=('judge_confidence', 'mean')
    ).reset_index()
    by_persona.to_csv(os.path.join(rep_dir, "by_persona.csv"), index=False)
    
    by_disease = df.groupby('disease').agg(
        n=('dialogue_id', 'count'),
        mean_total_score=('total_score', 'mean'),
        mean_case_specific_score=('case_specific_rubric_score', 'mean'),
        mean_universal_score=('universal_structure_score', 'mean'),
        mean_persona_score=('persona_adaptation_score', 'mean')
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