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
        data = load_json(f)
        parsed = DialogueJudgeResult(**data['parsed'])
        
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