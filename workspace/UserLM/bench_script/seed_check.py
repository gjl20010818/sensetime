"""看数据分布梳理一些bad_case可以分析的点
-check数据：
1.uuid是否有重复
-user_role查看数据分布:
1.统计user_role中的分布
    -性别比例（gender）、年龄分布（age）、工作数量（occupation分布）、婚姻状态（marital_status)、
-情绪类别统计
    emotion_tags分布统计
3.主题类别：topic统计
    topic_tags分布统计
1.topic的共情能力
"""

import json
import pandas as pd
from collections import Counter, defaultdict
from typing import List, Dict, Any
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import argparse


def read_jsonl(jsonl_path):
    with open(jsonl_path, encoding='utf-8') as f:
        res = [json.loads(line) for line in f.readlines()]
    return res

def check_uuid_duplicates(data):
    uuid_counts = Counter(item.get('uuid', '') for item in data)
    duplicates = {uuid: count for uuid, count in uuid_counts.items() 
                  if count > 1 and uuid}  
    return {
        'total_entries': len(data),
        'unique_uuids': len(uuid_counts),
        'duplicates_count': len(duplicates),
        'duplicates_detail': duplicates
    }

def analyze_user_role_distribution_zh(data):
    gender_counts = Counter()
    age_counts = Counter()
    occupation_counts = Counter()
    # marital_status_counts = Counter()
    # education_counts = Counter()
    # location_counts = Counter()
    
    for item in data:
        user_role = item.get('user_role', {})
        gender = user_role.get('gender', '未指定')
        gender_counts[gender] += 1
        
        age = str(user_role.get('age')).strip()
        if age is not None:
            age_counts[age] += 1
            
        occupation = user_role.get('occupation', '未指定')
        occupation_counts[occupation] += 1
        
        # marital = user_role.get('marital_status', '未指定')
        # marital_status_counts[marital] += 1
        
        # education = user_role.get('education_level', '未指定')
        # education_counts[education] += 1
        
        # location = user_role.get('location', '未指定')
        # location_counts[location] += 1
    
    return {
        'gender_distribution': dict(gender_counts),
        'age_distribution': dict(age_counts),
        'occupation_distribution': dict(occupation_counts),
        # 'marital_status_distribution': dict(marital_status_counts),
        # 'education_distribution': dict(education_counts),
        # 'location_distribution': dict(location_counts)
    }

def analyze_user_role_distribution_En(data):
    gender_counts = Counter()
    age_counts = Counter()
    occupation_counts = Counter()
    occupation_types = Counter()
    # marital_status_counts = Counter()
    # education_counts = Counter()
    # location_counts = Counter()
    
    for item in data:
        user_role = item.get('user_role', {})
        gender = user_role.get('gender', '未指定')
        gender_counts[gender] += 1
        
        age = str(user_role.get('age')).strip()
        if age is not None:
            age_counts[age] += 1
            
        occupation = user_role.get('occupation', '未指定')
        if isinstance(occupation,str):
            try: 
                occ_dict = json.loads(occupation)
                if isinstance(occ_dict,dict):
                    occupation_types[occ_dict.get('title','Unknown')] += 1
                else:
                    occupation_counts[str(occupation)] += 1
            except:
                occupation_counts[str(occupation)] += 1
        elif isinstance(occupation,dict):
            occupation_types[occupation.get('title', 'Unknown')] += 1
        else:
            occupation_counts[str(occupation)] += 1

        # marital = user_role.get('marital_status', '未指定')
        # marital_status_counts[marital] += 1
        
        # education = user_role.get('education_level', '未指定')
        # education_counts[education] += 1
        
        # location = user_role.get('location', '未指定')
        # location_counts[location] += 1
    
    return {
        'gender_distribution': dict(gender_counts),
        'age_distribution': dict(age_counts),
        'occupation_distribution': dict(occupation_counts),
        'occupation_type':dict(occupation_types)
        # 'marital_status_distribution': dict(marital_status_counts),
        # 'education_distribution': dict(education_counts),
        # 'location_distribution': dict(location_counts)
    }

def analyze_emotion_tags(data):
    emotion_counts = Counter()
    emotion_examples = defaultdict(list)
    
    for item in data:
        emotion_tags = item.get('emotion_tags', [])
        for tag in emotion_tags:
            emotion_counts[tag] += 1
            # if len(emotion_examples[tag]) < 2:  # 每个标签保存2个示例
                # emotion_examples[tag].append({
                #     'uuid': item.get('uuid', 'N/A'),
                #     'question_preview': str(item.get('question', {}).get('reply', ''))[:50] + '...' 
                #     if item.get('question') and item.get('question', {}).get('reply') else 'N/A'
                # })
    return {
        'emotion_tags_distribution': dict(emotion_counts),
        'top_emotions': emotion_counts.most_common(10),
        # 'emotion_examples': dict(emotion_examples)
    }

def analyze_topic_tags(data):
    topic_counts = Counter()
    topic_combinations = []
    topic_examples = defaultdict(list)
    for item in data:
        topic_tags = item.get('topic_tags', [])
        topic_combinations.append(tuple(sorted(topic_tags)))
        
        for tag in topic_tags:
            topic_counts[tag] += 1
            if len(topic_examples[tag]) < 2:  # 每个标签保存2个示例
                topic_examples[tag].append({
                    'uuid': item.get('uuid', 'N/A'),
                    'tags': topic_tags
                })    
    # 统计最常见的标签组合
    combination_counts = Counter(topic_combinations)
    return {
        'topic_distribution': dict(topic_counts),
        'top_topics': topic_counts.most_common(10),
        'top_combinations': combination_counts.most_common(10),
        'topic_examples': dict(topic_examples)
    }

def analyze_topic_tags_EN(data):
    topic_counts = Counter()
    topic_combinations = []
    topic_examples = defaultdict(list)
    
    for item in data:
        topic_tags = item.get('topic_tags', [])
        
        if isinstance(topic_tags, str):
            try:
                parsed = json.loads(topic_tags)
                if isinstance(parsed, list):
                    topic_tags = parsed
                else:
                    topic_tags = [topic_tags]
            except:
                if ',' in topic_tags:
                    topic_tags = [tag.strip() for tag in topic_tags.split(',')]
                else:
                    topic_tags = [topic_tags]
        elif not isinstance(topic_tags, list):
            topic_tags = [str(topic_tags)]
        
        topic_combinations.append(tuple(sorted(topic_tags)))
        
        for tag in topic_tags:
            tag_str = str(tag).strip()
            if tag_str:
                topic_counts[tag_str] += 1
                if len(topic_examples[tag_str]) < 2:  # Save 2 examples per tag
                    topic_examples[tag_str].append({
                        'uuid': item.get('uuid', 'N/A'),
                        'tags': topic_tags
                    })
    
    combination_counts = Counter(topic_combinations)
    
    return {
        'topic_distribution': dict(topic_counts),
        'top_topics': topic_counts.most_common(20),
        'top_combinations': combination_counts.most_common(10),
        'topic_examples': dict(topic_examples)
    }

def visualize_distributions_zh(data, output_dir: str = '/mnt/afs/gongjinglan/workspace/UserLM/bench_data_ZH_new/seed_data_ana'):
    Path(output_dir).mkdir(exist_ok=True)
    
    # 分析数据
    user_role_stats = analyze_user_role_distribution_zh(data)
    emotion_stats = analyze_emotion_tags(data)
    topic_stats = analyze_topic_tags(data)
    # 性别分布饼图
    plt.figure(figsize=(10, 8))
    plt.subplot(2, 2, 1)
    genders = list(user_role_stats['gender_distribution'].keys())
    counts = list(user_role_stats['gender_distribution'].values())
    colors = ['lightcoral', 'lightskyblue', 'lightgreen']
    plt.pie(counts, labels=genders, autopct='%1.1f%%', colors=colors[:len(genders)])
    plt.title('性别分布')
    
    # 年龄分布柱状图
    plt.subplot(2, 2, 2)
    ages = sorted(user_role_stats['age_distribution'].keys())
    age_counts = [user_role_stats['age_distribution'].get(age, 0) for age in ages]
    plt.bar([str(age) for age in ages], age_counts, color='skyblue')
    plt.title('年龄分布')
    plt.xlabel('年龄')
    plt.ylabel('数量')
    plt.xticks(rotation=45)
    
    # 情绪标签柱状图
    plt.subplot(2, 2, 3)
    emotions = [e[0] for e in emotion_stats['top_emotions'][:8]]
    emotion_counts = [e[1] for e in emotion_stats['top_emotions'][:8]]
    plt.barh(emotions, emotion_counts, color='lightcoral')
    plt.title('Top 8 情绪标签')
    plt.xlabel('数量')
    
    # 主题标签柱状图
    plt.subplot(2, 2, 4)
    topics = [t[0] for t in topic_stats['top_topics'][:8]]
    topic_counts = [t[1] for t in topic_stats['top_topics'][:8]]
    plt.barh(topics, topic_counts, color='lightgreen')
    plt.title('Top 8 主题标签')
    plt.xlabel('数量')
    
    plt.tight_layout()
    plt.savefig(f'{output_dir}/data_distribution_summary.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 保存详细数据为CSV
    pd.DataFrame({
        '性别': list(user_role_stats['gender_distribution'].keys()),
        '数量': list(user_role_stats['gender_distribution'].values())
    }).to_csv(f'{output_dir}/gender_distribution.csv', index=False, encoding='utf-8-sig')
    
    pd.DataFrame(emotion_stats['top_emotions'], columns=['情绪标签', '数量']).to_csv(
        f'{output_dir}/emotion_tags_distribution.csv', index=False, encoding='utf-8-sig'
    )
    
    pd.DataFrame(topic_stats['top_topics'], columns=['主题标签', '数量']).to_csv(
        f'{output_dir}/topic_tags_distribution.csv', index=False, encoding='utf-8-sig'
    )

def analyze_data_distribution_ZH(file_path: str, generate_visualizations: bool = True):
    """主分析函数"""
    print(f"正在分析文件: {file_path}")
    print("=" * 50)
    
    data = read_jsonl(file_path)
    print(f"✅ 成功加载 {len(data)} 条数据")
    
    if not data:
        print("❌ 没有找到有效数据")
        return
    
    print("\n🔍 检查UUID重复...")
    uuid_stats = check_uuid_duplicates(data)
    
    # print("🔍 检查first_q字段...")
    # first_q_stats = check_first_q(data)
    
    print("🔍 分析user_role分布...")
    user_role_stats = analyze_user_role_distribution_zh(data)
    
    print("🔍 分析emotion_tags分布...")
    emotion_stats = analyze_emotion_tags(data)
    
    print("🔍 分析topic_tags分布...")
    topic_stats = analyze_topic_tags(data)
    

    print("\n" + "=" * 50)
    print("📊 数据分布分析摘要")
    print("=" * 50)
    
    print(f"\n📁 总体统计:")
    print(f"  总记录数: {len(data)}")
    print(f"  唯一UUID数: {uuid_stats['unique_uuids']}")
    print(f"  重复UUID数: {uuid_stats['duplicates_count']}")
    
    if uuid_stats['duplicates_count'] > 0:
        print(f"  ⚠️ 警告: 发现重复UUID: {uuid_stats['duplicates_detail']}")
    
    # print(f"  包含first_q的记录: {first_q_stats['has_first_q_count']} ({first_q_stats['has_first_q_percentage']:.1f}%)")
    print(f"\n👤 User Role 分布:")
    print(f"  性别: {user_role_stats['gender_distribution']}")
    print(f"  年龄: {dict(sorted(user_role_stats['age_distribution'].items()))}")
    print(f"  职业Top 10: {dict(sorted(user_role_stats['occupation_distribution'].items(), key=lambda x: x[1], reverse=True)[:10])}")
    
    print(f"\n😊 情绪标签分布:")
    print("  Top 10 情绪标签:")
    for emotion, count in emotion_stats['top_emotions'][:10]:
        percentage = (count / len(data)) * 100
        print(f"    {emotion}: {count} ({percentage:.1f}%)")
    
    print(f"\n🏷️ 主题标签分布:")
    print("  Top 10 主题标签:")
    for topic, count in topic_stats['top_topics'][:10]:
        percentage = (count / len(data)) * 100
        print(f"    {topic}: {count} ({percentage:.1f}%)")
    
    all_results = {
        'total_entries': len(data),
        'uuid_stats': uuid_stats,
        # 'first_q_stats': first_q_stats,
        'user_role_stats': user_role_stats,
        'emotion_stats': emotion_stats,
        'topic_stats': topic_stats
    }

    # print("\n💾 保存详细数据到CSV...")
    try:
        with open('/mnt/afs/gongjinglan/workspace/UserLM/bench_data_ZH_new/seed_data_ana/seed_result.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)     
    except Exception as e:
        print(f"⚠️ 保存CSV时出错: {e}")
    
    print("\n" + "=" * 50)
    print("✅ 分析完成！")
    return all_results


def analyze_data_distribution_EN(file_path: str, generate_visualizations: bool = True):
    """主分析函数"""
    print(f"正在分析文件: {file_path}")
    print("=" * 50)
    
    data = read_jsonl(file_path)
    print(f"✅ 成功加载 {len(data)} 条数据")
    
    if not data:
        print("❌ 没有找到有效数据")
        return
    
    print("\n🔍 检查UUID重复...")
    uuid_stats = check_uuid_duplicates(data)
    
    # print("🔍 检查first_q字段...")
    # first_q_stats = check_first_q(data)
    
    print("🔍 分析user_role分布...")
    user_role_stats = analyze_user_role_distribution_En(data)
    
    print("🔍 分析emotion_tags分布...")
    emotion_stats = analyze_emotion_tags(data)
    
    print("🔍 分析topic_tags分布...")
    topic_stats = analyze_topic_tags_EN(data)
    

    # 3. 打印摘要报告
    print("\n" + "=" * 50)
    print("📊 数据分布分析摘要")
    print("=" * 50)
    
    print(f"\n📁 总体统计:")
    print(f"  总记录数: {len(data)}")
    print(f"  唯一UUID数: {uuid_stats['unique_uuids']}")
    print(f"  重复UUID数: {uuid_stats['duplicates_count']}")
    
    if uuid_stats['duplicates_count'] > 0:
        print(f"  ⚠️ 警告: 发现重复UUID: {uuid_stats['duplicates_detail']}")
    
    # print(f"  包含first_q的记录: {first_q_stats['has_first_q_count']} ({first_q_stats['has_first_q_percentage']:.1f}%)")
    print(f"\n👤 User Role 分布:")
    print(f"  性别: {user_role_stats['gender_distribution']}")
    print(f"  年龄: {dict(sorted(user_role_stats['age_distribution'].items()))}")
    print(f"  职业Top 10: {dict(sorted(user_role_stats['occupation_type'].items(), key=lambda x: x[1], reverse=True)[:10])}")
    
    print(f"\n😊 情绪标签分布:")
    print("  Top 10 情绪标签:")
    for emotion, count in emotion_stats['top_emotions'][:10]:
        percentage = (count / len(data)) * 100
        print(f"    {emotion}: {count} ({percentage:.1f}%)")
    
    print(f"\n🏷️ 主题标签分布:")
    print("  Top 10 主题标签:")
    for topic, count in topic_stats['top_topics'][:10]:
        percentage = (count / len(data)) * 100
        print(f"    {topic}: {count} ({percentage:.1f}%)")
    
    all_results = {
        'total_entries': len(data),
        'uuid_stats': uuid_stats,
        # 'first_q_stats': first_q_stats,
        'user_role_stats': user_role_stats,
        'emotion_stats': emotion_stats,
        'topic_stats': topic_stats
    }

    # print("\n💾 保存详细数据到CSV...")
    try:
        with open('/mnt/afs/gongjinglan/workspace/UserLM/bench_data_EN_new/seed_data_ana/seed_result.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)     
    except Exception as e:
        print(f"⚠️ 保存CSV时出错: {e}")
    
    print("\n" + "=" * 50)
    print("✅ 分析完成！")
    return all_results

def main():
    import sys
    parser = argparse.ArgumentParser(description='种子数据check')
    parser.add_argument("--type", type=str, default="zh", help="输入类型")
    parser.add_argument("--input_file", type=str, default="/mnt/afs/gongjinglan/workspace/UserLM/bench_data_ZH_new/first_q_role_1000.jsonl", help="输入（默认）文件路径")
    args = parser.parse_args()
    file_path = args.input_file
    type = args.type
    if type == "zh":
        try:
            analyze_data_distribution_ZH(file_path)
        except KeyboardInterrupt:
            print("\n\n用户中断")
        except Exception as e:
            print(f"分析过程中出错: {e}")
            import traceback
            traceback.print_exc()
    elif type == "en":
        try:
            analyze_data_distribution_EN(file_path)
        except KeyboardInterrupt:
            print("\n\n用户中断")
        except Exception as e:
            print(f"分析过程中出错: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("type不存在")

if __name__ == "__main__":
    main()