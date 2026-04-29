import json
import re

def extract_json_from_text(text: str):
    text = text.strip()
    pattern = re.compile(r'```(?:json)?(.*?)```', re.DOTALL)
    match = pattern.search(text)
    if match:
        text = match.group(1).strip()
    # Find matching brackets just in case
    start = text.find('[') if text.lstrip().startswith('[') else text.find('{')
    end = text.rfind(']') if text.lstrip().startswith('[') else text.rfind('}')
    if start != -1 and end != -1:
        text = text[start:end+1]
    return json.loads(text)

def validate_rubrics(rubrics: list):
    seen_ids = set()
    valid = []
    for r in rubrics:
        if 'rubric_id' not in r or not r['description']: continue
        if r['rubric_id'] in seen_ids: continue
        seen_ids.add(r['rubric_id'])
        imp = r.get('importance', 1)
        r['importance'] = max(1, min(3, int(imp)))
        valid.append(r)
    return valid

def validate_judge_result(result: dict, input_rubrics: list):
    input_rids = {r['rubric_id'] for r in input_rubrics}
    res_rids = {r['rubric_id'] for r in result.get('rubric_results', [])}
    
    for r in result.get('rubric_results', []):
        r['score'] = 1 if r.get('verdict') == 'Satisfied' else 0
        
    missing = input_rids - res_rids
    for m in missing:
        orig = next(ir for ir in input_rubrics if ir['rubric_id'] == m)
        result['rubric_results'].append({
            "rubric_id": m,
            "category": orig.get("category", "Unknown"),
            "importance": orig.get("importance", 1),
            "verdict": "Not Satisfied",
            "score": 0,
            "evidence": "Judge 输出缺失该项",
            "reason": "代码自动修补漏洞",
            "confidence": 0.0
        })
    return result