"""客观评测metrics"""
import sys
import json
import os
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
import functools
import openai_proxy
import getpass
import random
import time
import uuid
import copy
from multiprocessing import Pool, cpu_count
import requests
from pathlib import Path
import traceback
import re 
from glob import glob
import argparse
from collections import defaultdict, Counter
from prompt import build_eval_prompt_empathy_EN,build_eval_prompt_persona_fit_EN,build_eval_prompt_interaction_EN
sys.path.append('/mnt/afs/gongjinglan/workspace/Multiturn_data')
os.environ["OPENAI_API_KEY"] = "5b2cec881cccf499887845abc06d3c17"

RETRY_CONFIG = {
    'max_retries': 5,      
    'retry_delay': 2,      
    'backoff_factor': 1.5  
}
SUPPORTED_MODELS = [
    "Doubao-1.5-pro-32k",
    "Doubao-1.5-pro-32k-character-250228",
    "Doubao-1.5-vision-pro",
    "Doubao-1.5-thinking-pro",
    "doubao-1.5-thinking-vision-pro-250428",
    "doubao-1-5-thinking-pro-m-250428",
    "DeepSeek-R1",
    "Doubao-1.5-pro-32k",
    "DeepSeek-R1-250528",
    "DeepSeek-V3",
    "deepseek-v3.1-250821",
    "doubao-seed-1.6-250615",
    "doubao-seed-1.6-thinking-250615",
    "doubao-seed-1.6-flash-250615",
    "gpt-5-mini-2025-08-07",
    "gpt-5-nano-2025-08-07",
    "gpt-5-2025-08-07"
]

# model = "doubao-seed-1.6-thinking-250615"
# model = "gpt-5-2025-08-07"
model = "DeepSeek-R1-250528"
def append_to_jsonl(file_path, data):
    try:
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False) + '\n')
        return True
    except Exception as e:
        print(f"写入文件失败: {e}")
        return False
    
def read_jsonl(jsonl_path):
    with open(jsonl_path, encoding='utf-8') as f:
        res = [json.loads(line) for line in f.readlines()]
    return res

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
    
def one_ask(prompt,model):
    messages = [{
        "role": 'system',
        "content": [
            {
                "type": "text",
                "text": prompt
            }
        ]
    }]
    try:
        success, result = generate_with_proxy(messages, model)
        print(result)
        if success:
            res = result['data']['response_content']['choices'][0]['message']['content']
            print(res)
            return True, res
        else:
            return False, result
    except Exception as e:
        return False, str(e)

def generate_with_proxy(messages, model):
    if model not in SUPPORTED_MODELS:
        raise ValueError(f"不支持的模型: {model}")
    user = getpass.getuser()
    transaction_id = f"{user}-{model}"
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("请设置环境变量 OPENAI_API_KEY")
    client = openai_proxy.GptProxy(api_key=api_key)

    rsp = client.generate(
        messages=messages,
        model=model,
        channel_code="doubao",  # 豆包需要这一行
        reasoning={ "effort": "high" },
        transaction_id=transaction_id,
    )
    if rsp.ok:
        return True, rsp.json()
    else:
        return False, rsp.text


def one_ask_gpt(prompt,model):
    messages = [{
        "role": 'system',
        "content": [
            {
                "type": "text",
                "text": prompt
            }
        ]
    }]
    try:
        success, result = generate_with_proxy_gpt(messages, model)
        print(result)
        if success:
            res = result['data']['response_content']['choices'][0]['message']['content']
            print(res)
            return True, res
        else:
            return False, result
    except Exception as e:
        return False, str(e)

def generate_with_proxy_gpt(messages, model):
    if model not in SUPPORTED_MODELS:
        raise ValueError(f"不支持的模型: {model}")
    user = getpass.getuser()
    transaction_id = f"{user}-{model}"
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("请设置环境变量 OPENAI_API_KEY")
    client = openai_proxy.GptProxy(api_key=api_key)

    rsp = client.generate(
        messages=messages,
        model=model,
        # channel_code="doubao",  # 豆包需要这一行
        reasoning={ "effort": "high" },
        transaction_id=transaction_id,
    )
    if rsp.ok:
        return True, rsp.json()
    else:
        return False, rsp.text


def retry_api_call(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        last_exception = RuntimeError("API调用失败，但未捕获到具体异常")
        for attempt in range(RETRY_CONFIG['max_retries']):
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                last_exception = e
                if attempt < RETRY_CONFIG['max_retries'] - 1:  # 不是最后一次尝试
                    delay = RETRY_CONFIG['retry_delay'] * (RETRY_CONFIG['backoff_factor'] ** attempt)
                    print(f"API调用失败，第{attempt + 1}次重试，{delay}秒后重试... 错误: {e}")
                    time.sleep(delay)
                else:
                    print(f"API调用失败，已达最大重试次数{ RETRY_CONFIG['max_retries']}")
                    raise last_exception
        raise last_exception
    return wrapper

@retry_api_call  
def robust_one_ask(prompt, model):
    """带重试的one_ask"""
    return one_ask(prompt, model)

def robust_one_ask_gpt(prompt, model):
    """带重试的one_ask"""
    return one_ask_gpt(prompt, model)

def safe_format_conversation_history(conversations):
    if not conversations:
        return ""
    try:
        if not isinstance(conversations, list):
            print(f"[WARNING] conversations 不是列表: {type(conversations)}, 值: {conversations}")
            return ""
        formatted_text = []
        for idx, conv in enumerate(conversations):
            try:
                if isinstance(conv, dict) and "from" in conv and "value" in conv:
                    speaker = "Human" if conv["from"] == "human" else "Assistant"
                    content = conv["value"]
                    if content is None:
                        content = ""
                    elif not isinstance(content, (str, bytes)):
                        try:
                            content = str(content)
                        except:
                            content = ""
                    if isinstance(content, bytes):
                        try:
                            content = content.decode('utf-8')
                        except:
                            content = ""
                    if content:
                        try:
                            content = re.sub(r'<[^>]+>', '', content)
                        except Exception as e:
                            print(f"[WARNING] 移除HTML标签失败: {e}, content: {content}")
                    formatted_text.append(f"{speaker}: {content}")
                else:
                    print(f"[WARNING] 对话格式不正确: {conv}")
            except Exception as e:
                print(f"[WARNING] 处理单条对话失败: {e}")
                continue
        
        return "\n".join(formatted_text)
    except Exception as e:
        print(f"[ERROR] 格式化对话历史失败: {e}")
        return ""

def generate_eval_empathy(item):
    persona = item.get('role_info', '')
    uuid = item.get('uuid','')
    conversations = item.get('conv_list', [])
    formatted_conversation = safe_format_conversation_history(conversations)
    eval_prompt = build_eval_prompt_empathy_EN(persona, formatted_conversation)
    # print(eval_prompt)
    try: 
        success, response = robust_one_ask(eval_prompt, model)
        # success, response = robust_one_ask_gpt(eval_prompt, model)
        print(f"评测结果: {response}")
        if success:
            eval_result = extract_json(response)
            if eval_result is None:
                raise ValueError("无法解析模型返回的JSON")
            else:
                result = copy.deepcopy(item)
                result.update({
                    'api_success': True,
                    'model_response': eval_result
                })
                return result
        else:
            raise RuntimeError(f"模型调用失败: {response}")
    except Exception as e:
        print(f"[ERROR] {uuid} 生成评测结果失败: {e}")
        error_result = copy.deepcopy(item)
        error_result.update({
            'api_success': False,
            'error': str(e)
        })
        return error_result

def generate_eval_persona_fit(item):
    persona = item.get('role_info', '')
    uuid = item.get('uuid','')
    conversations = item.get('conv_list', [])
    formatted_conversation = safe_format_conversation_history(conversations)
    eval_prompt = build_eval_prompt_persona_fit_EN(persona, formatted_conversation)
    # print(eval_prompt)
    try: 
        success, response = robust_one_ask(eval_prompt, model)
        # success, response = robust_one_ask_gpt(eval_prompt, model)
        print(f"评测结果: {response}")
        if success:
            eval_result = extract_json(response)
            if eval_result is None:
                raise ValueError("无法解析模型返回的JSON")
            else:
                result = copy.deepcopy(item)
                result.update({
                    'api_success': True,
                    'model_response': eval_result
                })
                return result
        else:
            raise RuntimeError(f"模型调用失败: {response}")
    except Exception as e:
        print(f"[ERROR] {uuid} 生成评测结果失败: {e}")
        error_result = copy.deepcopy(item)
        error_result.update({
            'api_success': False,
            'error': str(e)
        })
        return error_result

def generate_eval_interaction(item):
    persona = item.get('role_info', '')
    uuid = item.get('uuid','')
    conversations = item.get('conv_list', [])
    formatted_conversation = safe_format_conversation_history(conversations)
    eval_prompt = build_eval_prompt_interaction_EN(persona, formatted_conversation)
    # print(eval_prompt)
    try: 
        success, response = robust_one_ask(eval_prompt, model)
        # success, response = robust_one_ask_gpt(eval_prompt, model)

        print(f"评测结果: {response}")
        if success:
            eval_result = extract_json(response)
            if eval_result is None:
                raise ValueError("无法解析模型返回的JSON")
            else:
                result = copy.deepcopy(item)
                result.update({
                    'api_success': True,
                    'model_response': eval_result
                })
                return result
        else:
            raise RuntimeError(f"模型调用失败: {response}")
    except Exception as e:
        print(f"[ERROR] {uuid} 生成评测结果失败: {e}")
        error_result = copy.deepcopy(item)
        error_result.update({
            'api_success': False,
            'error': str(e)
        })
        return error_result

def safe_call(func, arg, err_msg):
    """捕获 generate_first_answer/next_answer的底层崩溃异常"""
    try:
        result = func(arg)
        return result
    except Exception as e:
        print(f"[ERROR] {err_msg}: {e}")
        traceback.print_exc()
        return None

def process_single_item_wrapper(args_tuple):
    item, bench_type = args_tuple
    return process_single_item(item, bench_type)

def process_single_item(item,bench_type):
    try:
        if bench_type == "empathy":
            return generate_eval_empathy(item)
        elif bench_type == "persona_fit":
            return generate_eval_persona_fit(item)
        elif bench_type == "interaction":
            return generate_eval_interaction(item)
        else:
            raise ValueError(f"不支持的评测类型{bench_type}")
    except Exception as e:
        print(f"处理item出错: {e}")
        traceback.print_exc()
        error_result = copy.deepcopy(item)
        error_result.update({
            'api_success': False,
            'error': str(e),
            'process_timestamp': time.time()
        })
        return error_result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input_file', type=str, required=True, help='输入文件路径，包含待评测的对话数据')
    parser.add_argument('--output_file', type=str, required=True, help='输出文件路径，保存评测结果')
    parser.add_argument('--num_processes', type=int, default=None, help='并行工作进程数')
    parser.add_argument('--bench_type',type=str,required=True,help='主观评测类型')
    args = parser.parse_args()

    input_file = args.input_file
    output_file = args.output_file
    num_processes = args.num_processes
    bench_type = args.bench_type
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    print(f"读取输入文件: {input_file}")
    print(f"评测类型: {bench_type}")
    try:
        data_list = read_jsonl(input_file)
        print(f"成功读取 {len(data_list)} 条数据")
    except Exception as e:
        print(f"[ERROR] 读取输入文件失败: {e}")
        return
    with open(output_file, 'w', encoding='utf-8') as f:
        pass

    if args.num_processes is None:
        num_processes = min(cpu_count(), len(data_list))
    else:
        num_processes = min(args.num_processes, len(data_list))
        num_processes = max(1, num_processes)
    print(f"使用 {num_processes} 个进程处理数据")
    successful_results = []
    failed_results = []

    process_args = [(item,bench_type) for item in data_list]
    with Pool(processes=num_processes) as pool:
        with tqdm(total=len(data_list), desc="处理进度") as pbar:
            for i, result in enumerate(pool.imap_unordered(process_single_item_wrapper, process_args)):
                pbar.update()
                if result.get('api_success', False):
                    successful_results.append(result)
                    status_msg = f"成功处理 UUID: {result.get('uuid', '未知')}"
                else:
                    failed_results.append(result)
                    error_msg = result.get('error', '未知错误')
                    status_msg = f"处理失败 UUID: {result.get('uuid', '未知')}, 错误: {error_msg}"
                pbar.set_description(f"处理进度 (成功: {len(successful_results)}/失败: {len(failed_results)})")

                try:
                    append_to_jsonl(output_file, result)
                    print(f"\n{status_msg}")
                except Exception as e:
                    print(f"\n[ERROR] 写入结果失败 UUID: {result.get('uuid', '未知')}, 错误: {e}")                
    print(f"\n处理完成!")
    print(f"成功: {len(successful_results)} 条")
    print(f"失败: {len(failed_results)} 条")
    print(f"结果已保存至: {output_file}")    

if __name__ == "__main__":
    main()