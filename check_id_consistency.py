import os
import json
import glob

def check_ids():
    # 1. 获取 rubrics 中的所有 ID
    rubric_dir = "outputs/rubrics"
    rubric_files = glob.glob(os.path.join(rubric_dir, "*.json"))
    rubric_ids = set()
    for f in rubric_files:
        # 文件名格式通常是 case_id.json
        case_id = os.path.basename(f).replace(".json", "")
        rubric_ids.add(case_id)
    
    print(f"Total rubrics found: {len(rubric_ids)}")

    # 2. 获取对话模型生成的 ID
    models = ["claude-3-haiku-dialogues", "gpt-5-nano-dialogues"]
    # 排除 'aggregate' 文件夹，因为它通常包含合并后的数据
    subfolders = [
        "anxious_worried", "articulate_structured", "internet_influenced",
        "limited_knowledge_plain", "passive_brief", "poor_timeline_memory",
        "symptom_focused_sensitive", "vague_distracted"
    ]

    for model in models:
        print(f"\nChecking model: {model}")
        model_root = model
        if not os.path.exists(model_root):
            print(f"Directory {model_root} does not exist. Skipping.")
            continue

        for sub in subfolders:
            dialogue_file = os.path.join(model_root, sub, "dialogues.json")
            if not os.path.exists(dialogue_file):
                print(f"  [{sub}] dialogues.json not found.")
                continue
            
            try:
                with open(dialogue_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                dialogue_ids = {item["case_id"] for item in data}
                
                # 检查对话中的 ID 是否全部包含在 rubrics 中
                missing_in_rubric = dialogue_ids - rubric_ids
                
                print(f"  [{sub}] Total dialogues: {len(dialogue_ids)}")
                if not missing_in_rubric:
                    print(f"    - All {len(dialogue_ids)} dialogue IDs are covered by rubrics. (100% inclusion)")
                else:
                    print(f"    - WARNING: {len(missing_in_rubric)} IDs are in dialogues but NOT in rubrics!")
                    print(f"      Missing IDs: {sorted(list(missing_in_rubric))[:10]}{'...' if len(missing_in_rubric) > 10 else ''}")
            except Exception as e:
                print(f"  [{sub}] Error reading file: {e}")

if __name__ == "__main__":
    check_ids()
