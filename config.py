import os
from zhipuai import ZhipuAI
from openai import OpenAI
from dotenv import load_dotenv
import json
import requests

# 从项目根目录的 .env 加载配置，变量说明见 .env.example
load_dotenv()

service_provider = "qwen"

# OpenAI 兼容中转（gpt-4o-mini）
API_KEY = os.getenv("OPENAI_API_KEY", "")
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.key77qiqi.cn/v1")
# 火山引擎方舟（豆包 / DeepSeek-V3 / DeepSeek-R1）
Hot_URL = os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
doubao_key = os.getenv("ARK_DOUBAO_API_KEY", "")
dsr_key = os.getenv("ARK_DEEPSEEK_R1_API_KEY", "")
ds_key = os.getenv("ARK_DEEPSEEK_V3_API_KEY", "")
# 天翼云息壤
appkey1 = os.getenv("CTYUN_APP_KEY_1", "")
appkey2 = os.getenv("CTYUN_APP_KEY_2", "")
appkey3 = os.getenv("CTYUN_APP_KEY_3", "")
# 阿里云百炼（通义千问）
qwen_key = os.getenv("DASHSCOPE_API_KEY", "")
Qwen_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
# 智谱 GLM
zhipu_key = os.getenv("ZHIPU_API_KEY", "")

func_of_organs = {
    "肝脏":"主疏泄，调畅气机，疏泄胆汁，助脾运化;调节精神情志;有助于女子调经、男子泄精;肝又主藏血，具有贮藏血液和调节血量的功能。",
    "心(神)": "主血脉，又主神志",
    "脾胃": "主运化、消化水谷并转运精微和水液,脾主升清,上输精微并升举内",
    "肺": "有主气、司呼吸，主宣发、肃降通调水道，朝百脉，主治节等。",
    "肾脏": "主藏精，主生长、发育与生殖，又主水，主纳气。",
}

def call_tianyi(user_content, appkey, model_id, json_format):
    # 定义接口URL和请求头
    if json_format:
        messages = [{"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。"""},{"role": "user", "content": user_content}]
    else:
        messages = [{"role": "system", "content": """你是一个具备中医知识的智能体"""},{"role": "user", "content": user_content}]
    url = 'https://wishub-x1.ctyun.cn/v1/chat/completions'
    headers = {
        'Authorization': 'Bearer {}'.format(appkey),  # 替换为你的 APP_KEY
        'Content-Type': 'application/json'
    }
    data = {
        "model": model_id,  
        "stream": False,
        "messages": messages
    }
    response = requests.post(url, headers=headers, data=json.dumps(data))
    # 打印响应内容
    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        print(f"请求失败，状态码：{response.status_code}, 错误信息：{response.text}")
        print(response.json())
        print(user_content)
    

def call_doubao(user_content):
    api_key = doubao_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220160643-7b5cr",
        temperature=0.7,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_ds(user_content):
    api_key = ds_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220100624-qjmg4",
        temperature=0.7,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_dsr(user_content):
    api_key = dsr_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220160557-xjls5",
        temperature=0.7,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_qwent(user_content):
    api_key = qwen_key
    client = OpenAI(base_url=Qwen_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="qwen-max-latest",
        temperature=1.2,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。请仅输出json对象本身，不要使用markdown格式。引号前面不要使用\。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_qwent_turbo(user_content):
    api_key = qwen_key
    client = OpenAI(base_url=Qwen_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="qwen-turbo-latest",
        temperature=1.2,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。请仅输出json对象本身，不要使用markdown格式。引号前面不要使用\。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_qwen(user_content):
    api_key = qwen_key
    client = OpenAI(base_url=Qwen_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="qwen-max-latest",
        temperature=0.6,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。请仅输出json对象本身，不要使用markdown格式。引号前面不要使用\。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_qwen_turbo(user_content):
    api_key = qwen_key
    client = OpenAI(base_url=Qwen_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="qwen-turbo-latest",
        temperature=0.6,
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。请根据指令使用指定的JSON对象结构。请仅输出json对象本身，不要使用markdown格式。引号前面不要使用\。"""},
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_qwenNoJson(user_content):
    api_key = qwen_key
    client = OpenAI(base_url=Qwen_URL,api_key=api_key)
    
    system_content = """你是一个具备中医知识的智能体"""
    
    # 记录输入到文件
    
    
    completion = client.chat.completions.create(
        model="qwen-max-latest",
        temperature=0.6,
        messages=[
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ],
    )
    
    response = completion.choices[0].message.content
    
    # 记录输出到文件
    with open("NoJsonDebug.txt", "a", encoding="utf-8") as f:
        f.write(f"System: {system_content}\n")
        f.write(f"Input: {user_content}\n\n")
        f.write(f"Output: {response}\n\n")
        f.write("-" * 50 + "\n\n")
    
    return response

def call_glm_4(user_content):
    client = ZhipuAI(api_key=zhipu_key)
    response = client.chat.completions.create(
        model="glm-4-flash",  
        messages=[
            {"role": "system", "content": """你是一个具备中医知识的智能体"""},
            {"role": "user", "content": user_content}
        ],
        # response_format = {
        # 'type': 'json_object'
        # }
    )
    return response.choices[0].message.content

def call_gpt_4o_mini(user_content):
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_content}
        ],
        response_format = {"type": "json_object"}
    )
    return completion.choices[0].message.content


def call_llm(provider, model_name, user_content):
    model_id = "43ac83747cb34730a00b7cfe590c89ac"
    if provider == "tianyi":
        if model_name == "doubao":
            # model_id = "9dc913a037774fc0b248376905c85da5"
            answer =  call_tianyi(user_content, appkey1, model_id, True)
        if model_name == "ds":
            # model_id = "9dc913a037774fc0b248376905c85da5"
            answer =  call_tianyi(user_content, appkey2, model_id, True)
        if model_name == "dsr":
            # model_id = "9dc913a037774fc0b248376905c85da5"
            # model_id = "7ba7726dad4c4ea4ab7f39c7741aea68"
            answer =  call_tianyi(user_content, appkey3, model_id, True)
        if model_name == "glm":
            # answer =  call_glm_4(user_content)
            answer =  call_tianyi(user_content, appkey2, model_id, False)
    if provider == "hot":
        if model_name == "doubao":
            answer =  call_doubao(user_content)
        if model_name == "ds":
            answer =  call_ds(user_content)
        if model_name == "dsr":
            answer =  call_dsr(user_content)
        if model_name == "glm":
            answer =  call_glm_4(user_content)
        if model_name == "qwen":
            answer =  call_qwen(user_content)
        if model_name == "qwent":
            answer =  call_qwent(user_content)
    if provider == "qwen":
        if model_name == "qwent":
            answer =  call_qwent(user_content)
        elif model_name == "qwenNoJson":
            answer =  call_qwenNoJson(user_content)
        elif model_name == "qwenTurbo":
            answer =  call_qwen_turbo(user_content)
        elif model_name == "qwentTurbo":
            answer =  call_qwent_turbo(user_content)
        else:
            answer =  call_qwen(user_content)
    return answer
    
if __name__ == '__main__':
    print(call_llm("doubao", "心脏病如何运动康复?"))