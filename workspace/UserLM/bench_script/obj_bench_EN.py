"""计算obj得分的脚本 EN的大小写转换"""
import json
from typing import List, Dict, Tuple
from collections import defaultdict

def extract_json(text):
    try:
        return json.loads(text)
    except:
        import re
        match = re.search(r'\{.*\}', text, re.S)
        if match:
            try:
                return json.loads(match.group(0))
            except:
                return None
        return None
    
def read_jsonl(jsonl_path):
    with open(jsonl_path, encoding='utf-8') as f:
        res = [json.loads(line) for line in f.readlines()]
    return res

def normalize_to_lowercase(value):
    """
    递归地将字符串值转换为小写
    """
    if isinstance(value, str):
        return value.lower()
    elif isinstance(value, list):
        return [normalize_to_lowercase(item) for item in value]
    elif isinstance(value, dict):
        return {key: normalize_to_lowercase(val) for key, val in value.items()}
    else:
        return value
    
def extract_conversations_from_jsonl(file):
    """
    包含所有对话轮次的列表
    """
    all_conversations = []
    data = read_jsonl(file)
    for obj in data:
        conv_state = obj.get('conv_state', [])
        if not isinstance(conv_state, list):
            print(f"警告: conv_state不是列表类型: {type(conv_state)}")
            continue            
        # 将对话按轮次分组 (human + gpt 为一轮)
        conversation_rounds = []
        current_round = []
        for i, turn in enumerate(conv_state):
            if not isinstance(turn, dict):
                print(f"警告: 第{i}个turn不是字典类型: {type(turn)}")
                continue
            # 根据from字段判断说话者
            speaker = turn.get('from', '')
            if speaker == 'human':
                if current_round and len(current_round) == 2:
                    conversation_rounds.append(current_round)
                elif current_round and len(current_round) == 1:
                    conversation_rounds.append(current_round)
                current_round = [turn]
            elif speaker == 'gpt':
                current_round.append(turn)
                if len(current_round) == 2:
                    conversation_rounds.append(current_round)
                    current_round = []
            else:
                print(f"警告: 未知的说话者: {speaker}")
        # 处理最后一轮
        if current_round:
            conversation_rounds.append(current_round)
        all_conversations.extend(conversation_rounds)
    return all_conversations

def extract_labels_from_conversation(conversation_round):
    """
    从一轮对话中提取human和gpt的标签
    """
    human_labels = {
        'explicit_intent': None,
        'latent_intent': None,
        'emotion_state': None
    }
    gpt_labels = {
        'explicit_intent_pre': None,
        'latent_intent_pre': None,
        'emotion_state_pre': None
    }
    
    if conversation_round and len(conversation_round) >= 1:
        human_turn = conversation_round[0]
        explicit_intent = human_turn.get('explicit_intent')
        latent_intent = human_turn.get('latent_intent')
        emotion_state = human_turn.get('emotion_state')

        human_labels['explicit_intent'] = normalize_to_lowercase(explicit_intent) if explicit_intent is not None else None
        human_labels['latent_intent'] = normalize_to_lowercase(latent_intent) if latent_intent is not None else None
        human_labels['emotion_state'] = normalize_to_lowercase(emotion_state) if emotion_state is not None else None
    

    if len(conversation_round) >= 2:
        gpt_turn = conversation_round[1]
        explicit_intent_pre = gpt_turn.get('explicit_intent_pre')
        latent_intent_pre = gpt_turn.get('latent_intent_pre')
        emotion_state_pre = gpt_turn.get('emotion_state_pre')

        gpt_labels['explicit_intent_pre'] = normalize_to_lowercase(explicit_intent_pre) if explicit_intent_pre is not None else None
        gpt_labels['latent_intent_pre'] = normalize_to_lowercase(latent_intent_pre) if latent_intent_pre is not None else None
        gpt_labels['emotion_state_pre'] = normalize_to_lowercase(emotion_state_pre) if emotion_state_pre is not None else None
    
    return human_labels, gpt_labels

def convert_to_hashable(value):
    if value is None:
        return None
    elif isinstance(value, list):
        return tuple(convert_to_hashable(item) for item in value)
    elif isinstance(value, dict):
        return tuple(sorted((k, convert_to_hashable(v)) for k, v in value.items()))
    else:
        return value

def values_equal(value1, value2):
    if value1 is None or value2 is None:
        return value1 == value2
    hashable1 = convert_to_hashable(value1)
    hashable2 = convert_to_hashable(value2)
    return hashable1 == hashable2

def calculate_accuracy(predictions, ground_truths):
    """
    计算准确率(0-1之间)
    """
    if not predictions or not ground_truths or len(predictions) != len(ground_truths):
        return 0.0
    
    correct = 0
    total = 0
    for pred, truth in zip(predictions, ground_truths):
        if pred is None or truth is None:
            continue
        if values_equal(pred, truth):
            correct += 1
        total += 1
    
    return correct / total if total > 0 else 0.0

def evaluate_conversations(input):
    """
    主评估函数
    """
    all_conversation_rounds = extract_conversations_from_jsonl(input)
    
    print(f"总对话轮次数: {len(all_conversation_rounds)}")
        
    explicit_intent_preds = []
    explicit_intent_truths = []
    
    latent_intent_preds = []
    latent_intent_truths = []
    
    emotion_state_preds = []
    emotion_state_truths = []
    
    stats = {
        'total_rounds': len(all_conversation_rounds),
        'valid_explicit_intent_pairs': 0,
        'valid_latent_intent_pairs': 0,
        'valid_emotion_state_pairs': 0
    }
    
    for i, round in enumerate(all_conversation_rounds):
        human_labels, gpt_labels = extract_labels_from_conversation(round)
        
        # 显性意图
        if (human_labels['explicit_intent'] is not None and 
            gpt_labels['explicit_intent_pre'] is not None):
            explicit_intent_truths.append(human_labels['explicit_intent'])
            explicit_intent_preds.append(gpt_labels['explicit_intent_pre'])
            stats['valid_explicit_intent_pairs'] += 1
        
        # 隐性意图
        if (human_labels['latent_intent'] is not None and 
            gpt_labels['latent_intent_pre'] is not None):
            latent_intent_truths.append(human_labels['latent_intent'])
            latent_intent_preds.append(gpt_labels['latent_intent_pre'])
            stats['valid_latent_intent_pairs'] += 1
        
        # 情感状态数据
        if (human_labels['emotion_state'] is not None and 
            gpt_labels['emotion_state_pre'] is not None):
            emotion_state_truths.append(human_labels['emotion_state'])
            emotion_state_preds.append(gpt_labels['emotion_state_pre'])
            stats['valid_emotion_state_pairs'] += 1
    
    # 计算准确率
    explicit_intent_accuracy = calculate_accuracy(explicit_intent_preds, explicit_intent_truths)
    latent_intent_accuracy = calculate_accuracy(latent_intent_preds, latent_intent_truths)
    emotion_state_accuracy = calculate_accuracy(emotion_state_preds, emotion_state_truths)
    
    # 计算混淆矩阵
    confusion_matrix = {
        'explicit_intent': defaultdict(lambda: defaultdict(int)),
        'latent_intent': defaultdict(lambda: defaultdict(int)),
        'emotion_state': defaultdict(lambda: defaultdict(int))
    }
    
    for pred, truth in zip(explicit_intent_preds, explicit_intent_truths):
        if pred is not None and truth is not None:
            pred_key = str(convert_to_hashable(pred))
            truth_key = str(convert_to_hashable(truth))
            confusion_matrix['explicit_intent'][truth_key][pred_key] += 1
    
    for pred, truth in zip(latent_intent_preds, latent_intent_truths):
        if pred is not None and truth is not None:
            pred_key = str(convert_to_hashable(pred))
            truth_key = str(convert_to_hashable(truth))
            confusion_matrix['latent_intent'][truth_key][pred_key] += 1
    
    for pred, truth in zip(emotion_state_preds, emotion_state_truths):
        if pred is not None and truth is not None:
            pred_key = str(convert_to_hashable(pred))
            truth_key = str(convert_to_hashable(truth))
            confusion_matrix['emotion_state'][truth_key][pred_key] += 1
    
    results = {
        'statistics': stats,
        'accuracy_scores': {
            'explicit_intent_accuracy': explicit_intent_accuracy,
            'latent_intent_accuracy': latent_intent_accuracy,
            'emotion_state_accuracy': emotion_state_accuracy
        },
        'detailed_scores': {
            'explicit_intent': {
                'accuracy': explicit_intent_accuracy,
                'total_pairs': stats['valid_explicit_intent_pairs'],
                'predictions_sample': explicit_intent_preds[:5],
                'ground_truths_sample': explicit_intent_truths[:5]
            },
            'latent_intent': {
                'accuracy': latent_intent_accuracy,
                'total_pairs': stats['valid_latent_intent_pairs'],
                'predictions_sample': latent_intent_preds[:5],
                'ground_truths_sample': latent_intent_truths[:5]
            },
            'emotion_state': {
                'accuracy': emotion_state_accuracy,
                'total_pairs': stats['valid_emotion_state_pairs']
            }
        },
        'confusion_matrix': confusion_matrix
    }
    return results

def print_results(results: Dict):
    """打印评估结果"""
    print("=" * 50)
    print("评估结果")
    print("=" * 50)
    
    print(f"\n统计信息:")
    print(f"总对话轮次: {results['statistics']['total_rounds']}")
    print(f"有效显性意图对: {results['statistics']['valid_explicit_intent_pairs']}")
    print(f"有效隐性意图对: {results['statistics']['valid_latent_intent_pairs']}")
    print(f"有效情感状态对: {results['statistics']['valid_emotion_state_pairs']}")
    
    print(f"\n准确率:")
    print(f"显性意图预测准确率: {results['accuracy_scores']['explicit_intent_accuracy']:.4f} ({results['accuracy_scores']['explicit_intent_accuracy']*100:.2f}%)")
    print(f"隐性意图预测准确率: {results['accuracy_scores']['latent_intent_accuracy']:.4f} ({results['accuracy_scores']['latent_intent_accuracy']*100:.2f}%)")
    print(f"情感状态预测准确率: {results['accuracy_scores']['emotion_state_accuracy']:.4f} ({results['accuracy_scores']['emotion_state_accuracy']*100:.2f}%)")
    

def convert_defaultdict_for_json(obj):
    if isinstance(obj, defaultdict):
        return {k: convert_defaultdict_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, dict):
        return {k: convert_defaultdict_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [convert_defaultdict_for_json(item) for item in obj]
    else:
        return obj

def save_results_to_file(results, output_file):
    def default_serializer(obj):
        if isinstance(obj, (set, tuple)):
            return list(obj)
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        return str(obj)
    
    results_copy = dict(results)
    results_copy['confusion_matrix'] = convert_defaultdict_for_json(results['confusion_matrix'])
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results_copy, f, ensure_ascii=False, indent=2, default=default_serializer)
    print(f"\n结果已保存到: {output_file}")


if __name__ == "__main__":
    jsonl_file = "/mnt/afs/gongjinglan/workspace/UserLM/bench_data_EN_new/gpt/test_q_role_999_gpt.jsonl"
    results = evaluate_conversations(jsonl_file)
    print_results(results)
    save_results_to_file(results, "/mnt/afs/gongjinglan/workspace/UserLM/result_data_EN_new/1000/obj_gpt_999.json")