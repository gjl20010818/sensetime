import json
import re
from collections import defaultdict
from typing import Dict, List


def extract_json(text):
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{.*\}', text, re.S)
        return json.loads(m.group()) if m else None

def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]

# def extract_turn_scores(item):
#     resp = item.get("model_response") or item.get("response")
#     if isinstance(resp, str):
#         resp = extract_json(resp)
#     if not isinstance(resp, dict):
#         return {}
#     scores = {}
#     for k, v in resp.items():
#         if k.startswith("turn") and isinstance(v, dict):
#             score = v.get("score")
#             if isinstance(score, (int, float)):
#                 scores[k] = score
#     return scores

def extract_turn_scores(item, max_turns=10):
    """10 truns
    """
    resp = item.get("model_response") or item.get("response")
    
    if isinstance(resp, str):
        resp = extract_json(resp)
    
    if not isinstance(resp, dict):
        return {}
    
    scores = {}
    
    for i in range(1, max_turns + 1):
        turn_key = f"turn{i}"
        
        if turn_key in resp:
            turn_data = resp[turn_key]
            
            if isinstance(turn_data, dict):
                score = turn_data.get("score")
                
                if isinstance(score, (int, float)):
                    scores[turn_key] = score
                elif isinstance(score, str) and score.replace('.', '', 1).isdigit():
                    try:
                        scores[turn_key] = float(score)
                    except (ValueError, TypeError):
                        continue
            elif isinstance(turn_data, (int, float)):
                scores[turn_key] = turn_data
    
    return scores

# 可以设置weight权重，来按照轮次计算平均分
def calc_weighted_score(scores_by_sample,weights):
    turn_scores = defaultdict(list)
    for sample_scores in scores_by_sample.values():
        for turn, score in sample_scores.items():
            turn_scores[turn].append(score)

    turn_avg = {t: sum(v) / len(v) for t, v in turn_scores.items()}

    if weights is None:
        weights = {t: 1.0 for t in turn_avg}

    weighted_sum, weight_sum = 0.0, 0.0
    for t, avg in turn_avg.items():
        w = weights.get(t, 1.0)
        weighted_sum += avg * w
        weight_sum += w

    overall_avg = sum(
        s for scores in scores_by_sample.values() for s in scores.values()
    ) / max(1, sum(len(v) for v in scores_by_sample.values()))

    return {
        "weighted_average": weighted_sum / weight_sum if weight_sum else 0.0,
        "overall_average": overall_avg, 
        "turn_averages": turn_avg,
        "weights": weights,
    }


def process_jsonl(
    input_path: str,
    output_path: str = None,
    weights: Dict[str, float] = None,
):
    data = read_jsonl(input_path)

    scores_by_sample = {}
    for i, item in enumerate(data):
        scores = extract_turn_scores(item)
        if scores:
            scores_by_sample[f"sample_{i:04d}"] = scores

    stats = calc_weighted_score(scores_by_sample, weights)

    summary = {
        "total_samples": len(data),
        "valid_samples": len(scores_by_sample),
        "valid_rate": len(scores_by_sample) / max(1, len(data)),
        "final_score": stats,
    }

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "summary": summary,
                    "scores_by_sample": scores_by_sample,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

    return summary

if __name__ == "__main__":
    result = process_jsonl(
        "/mnt/afs/gongjinglan/workspace/UserLM/result_data_EN_new/1000/sub_interaction_gpt_999.jsonl",
        "/mnt/afs/gongjinglan/workspace/UserLM/result_data_EN_new/1000/sub_interaction_gpt_result.jsonl",
        weights = {
        "turn1": 0.2,
        "turn2": 0.2,
        "turn3": 0.05,
        "turn4": 0.05,
        "turn5": 0.05,
        "turn6": 0.05,
        "turn7": 0.05,
        "turn8": 0.05,
        "turn9": 0.15,
        "turn10": 0.15
},
    )
    print(result)
