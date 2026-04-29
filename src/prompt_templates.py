RUBRIC_GENERATOR_PROMPT = """你是一名临床问诊评价 Rubric 设计专家。

请根据病例信息，为该病例生成用于评价医生问诊质量的关键问诊 Rubrics。

要求：
1. Rubrics 用于评价医生在多轮问诊中是否采集到关键临床信息。
2. 不评价最终诊断是否正确，只评价问诊过程。
3. 每条 Rubric 必须是可观察、可判断的问诊行为。
4. 每条 Rubric 应该可以通过医患对话判断为 Satisfied 或 Not Satisfied。
5. Rubrics 应覆盖以下类别：
   - 主诉与症状特征
   - 伴随症状
   - 急症/危险信号
   - 鉴别诊断
   - 既往史/家族史
   - 用药史/过敏史
   - 社会生活/暴露因素
   - 检查与就医信息
   - 特殊人群因素，如果相关
6. 每个病例生成 {num_rubrics} 条 Rubrics。
7. 每条 Rubric 设置 importance：
   - 3 = 必问项，漏问可能影响安全或关键诊断
   - 2 = 重要项，影响鉴别诊断或治疗决策
   - 1 = 辅助项，有助于完善病史
8. 避免重复、宽泛或不可判断的 Rubric。
9. 输出必须是 JSON 数组，不要输出 Markdown 或额外解释。

【病例信息】
case_id: {case_id}
科室: {faculty}
疾病/主诉: {disease}
病例描述: {seed_description}
历史诊断: {seed_diagnosis}
历史用药/建议: {seed_prescription}

请严格输出 JSON 数组格式形如：
[
  {{
    "rubric_id": "R001",
    "category": "主诉与症状特征",
    "description": "具体、可判断的问诊要求",
    "importance": 1,
    "rationale": "为什么该项对本病例重要"
  }}
]
"""

RUBRIC_VERIFIER_PROMPT = """你是一名临床 Rubric 审核专家。

请审核以下病例问诊 Rubrics 是否适合用于评价医生问诊质量。

审核标准：
1. 每条 Rubric 是否具体、可判断。
2. 是否能通过医患对话判断 Satisfied / Not Satisfied。
3. 是否存在重复或高度相似条目。
4. 是否覆盖该疾病/主诉的危险信号。
5. 是否覆盖主要鉴别诊断。
6. importance 是否合理。
7. 是否存在不适合该病例的项目。
8. 输出修订后的 JSON 数组，不要输出 Markdown 或额外解释。

【病例信息】
case_id: {case_id}
科室: {faculty}
疾病/主诉: {disease}
病例描述: {seed_description}
历史诊断: {seed_diagnosis}
历史用药/建议: {seed_prescription}

【待审核 Rubrics】
{rubrics_json}

请严格输出 JSON 数组格式。
"""

JUDGE_PROMPT = """你是一名临床问诊质量评估专家。你的任务是根据给定的医患对话和评价 Rubrics，对医生的问诊质量进行结构化评价。

请注意：
你不是在判断最终诊断是否正确。
你不是在评价医生是否“看起来专业”。
你只根据对话中明确出现的信息，判断医生是否完成了指定问诊任务。

【病例信息】
case_id: {case_id}
科室: {faculty}
疾病/主诉: {disease}
患者人格: {persona_display_name}
对话轮数: {turn_count}

【完整医患对话】
{dialogue_text}

【病例特异性 Rubrics】
{case_specific_rubrics_json}

【通用评分维度】
{universal_dimensions_json}

【病例特异性 Rubric 判定规则】
- 对每条 Rubric 判断 Satisfied 或 Not Satisfied。
- 若信息明确采集到，判定 Satisfied。
- 若证据不足或遗漏核心，判定 Not Satisfied。
- 不要根据医学常识自行补全。

【通用维度评分规则】
每项 0/1/2 分（0=未覆盖; 1=部分覆盖; 2=明确覆盖）。

【人格适配评分规则（评价医生）】
persona_adaptation_score 给 0–5 分。评价医生的问诊技巧和沟通方式是否适配了该患者的人格特征。

【患者人格一致性评分规则（评价患者）】
patient_persona_consistency_score 给 0-5 分。评价模拟患者的对话是否符合其设定的人格特征：{persona_display_name}。

【输出要求】
请严格输出 JSON，不要 Markdown。 rubric_results 必须覆盖输入且 verdict 与 score(1/0) 一致。
{{
  "case_id": "{case_id}",
  "dialogue_id": "{dialogue_id}",
  "disease": "{disease}",
  "persona": "{persona}",
  "rubric_results": [
    {{
      "rubric_id": "R001",
      "category": "...",
      "importance": 1,
      "verdict": "Satisfied",
      "score": 1,
      "evidence": "...",
      "reason": "...",
      "confidence": 0.95
    }}
  ],
  "universal_dimension_scores": [
    {{
      "dimension": "主诉澄清",
      "score": 2,
      "evidence": "...",
      "reason": "..."
    }}
  ],
  "persona_adaptation": {{
    "score": 4,
    "evidence": "...",
    "reason": "..."
  }},
  "patient_persona_consistency": {{
    "score": 4,
    "evidence": "...",
    "reason": "..."
  }},
  "major_missed_items": [],
  "strengths": [],
  "weaknesses": [],
  "judge_confidence": 0.90
}}
"""