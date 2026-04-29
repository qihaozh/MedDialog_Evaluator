# MedDialogueEval

通用 LLM-as-a-Judge 评估框架，用于批量评估模拟医患对话的问诊质量。

## 核心原则
1. 每个 case_id 生成一套 case-specific medical rubrics。
2. 同一个 case_id 的不同 persona 对话共用一套医学 rubrics。
3. 统一 Judge Prompt 评分。
4. 综合评分公式：
   `S_total = 0.55 * S_case + 0.30 * S_universal + 0.15 * S_persona`
   (最终分数由代码计算)

## 安装与配置
```bash
pip install -r requirements.txt
```
复制项目根目录下的 `.env` 文件模板，并修改为您自己的信息：
```env
GEMINI_API_KEY="your-api-key"
GEMINI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
```
根据需要修改 `config.yaml`。

## 运行流程
```bash
# 1. 生成病例特异性 Rubrics (可使用 --max-cases N 测试前 N 个病例)
python run_generate_rubrics.py --config config.yaml --max-cases 3

# 2. 批量评估医患对话 (可使用 --max-dialogues N 测试前 N 个对话)
python run_judge_dialogues.py --config config.yaml --max-dialogues 5

# 3. 聚合结果并生成报告
python run_aggregate_results.py --config config.yaml
```\n