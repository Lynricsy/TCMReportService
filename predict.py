from zhipuai import ZhipuAI
from openai import OpenAI
import json, time
import concurrent.futures
from report import parse_markdown_json
import sys
sys.stdout.flush()


from config import API_KEY, BASE_URL, Hot_URL, doubao_key, dsr_key, ds_key, zhipu_key

system_content = {"role": "system", "content": """你是一名在问诊辩型方面非常权威的老中医, 请你根据患者的主诉, 判断他是哪种证型？。
请返回一个dict对象, 以json格式输出答案:\n{"reason": 解释诊断过程, "name": 中医证型规范名称}"""}

def handle_output(sen):
    x = parse_markdown_json(sen)
    if x != False:
        return x
    else:
        return sen

def call_doubao(user_content):
    api_key = doubao_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220160643-7b5cr",
        messages=[
            system_content,
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_ds(user_content):
    api_key = ds_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220100624-qjmg4",
        messages=[
            system_content,
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_dsr(user_content):
    api_key = dsr_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220160557-xjls5",
        messages=[
            system_content,
            {"role": "user", "content": user_content}
        ],
    )
    return completion.choices[0].message.content

def call_glm_4(user_content):
    client = ZhipuAI(api_key=zhipu_key)
    response = client.chat.completions.create(
        model="glm-4-flash",  
        messages=[
            system_content,
            {"role": "user", "content": user_content}
        ],
    )
    return response.choices[0].message.content

def call_llm(model_name, user_content):
    if model_name == "doubao":
        answer =  call_doubao(user_content)
    if model_name == "ds":
        answer =  call_ds(user_content)
    if model_name == "dsr":
        answer =  call_dsr(user_content)
    if model_name == "glm":
        answer =  call_glm_4(user_content)
    return answer


def assemble_input(patient):
    base_content = "患者主诉:{}".format(patient["condition"])
    if "age" in patient.keys():
        base_content += "年龄:{}岁".format(patient["age"])
    if "gender" in patient.keys():
        base_content += ", 性别:{}\n".format(patient["gender"])
    return {
        "id": patient["id"],
        "input": base_content,
        "syndrome": patient["syndrome"]
    }

# def call_different_llm(sentence):
#     with concurrent.futures.ThreadPoolExecutor() as executor:
#         doubao_exe = executor.submit(call_doubao, sentence)
#         dsr_exe = executor.submit(call_dsr, sentence)
#         ds_exe = executor.submit(call_ds, sentence)
#         glm_exe = executor.submit(call_glm_4, sentence)
#         doubao_result = doubao_exe.result()
#         dsr_result = dsr_exe.result()
#         ds_result = ds_exe.result()
#         glm_result = glm_exe.result()
#     return {
#         "doubao_result":handle_output(doubao_result), 
#         "dsr_result":handle_output(dsr_result),
#         "ds_result": handle_output(ds_result), 
#         "glm_result": handle_output(glm_result), 
#     }
    
import concurrent.futures
import time

def call_different_llm(sentence):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        start_times = {}
        end_times = {}

        def timed_call(func, name, *args):
            start_times[name] = time.perf_counter()
            result = func(*args)
            end_times[name] = time.perf_counter()
            return result

        future_to_name = {
            executor.submit(timed_call, call_doubao, "doubao", sentence): "doubao",
            executor.submit(timed_call, call_dsr, "dsr", sentence): "dsr",
            executor.submit(timed_call, call_ds, "ds", sentence): "ds",
            executor.submit(timed_call, call_glm_4, "glm", sentence): "glm",
        }

        results = {}
        for future, name in future_to_name.items():
            results[f"{name}_result"] = handle_output(future.result())

        execution_times = {name: end_times[name] - start_times[name] for name in start_times}

    return results, execution_times


if __name__ == '__main__':
    with open("/data/tcm/clinical_excel_with_ids.json") as f:
        data = json.load(f)
    predictions = []
    for d in data[:10]:
        if int(d["id"]) > 713:
            one_patient = assemble_input(d)
            result = call_different_llm(one_patient["input"])
            try:
                print("id:{}".format(one_patient["id"]))
                print(result["doubao_result"]["name"], result["dsr_result"]["name"], result["ds_result"]["name"], result["glm_result"]["name"])
                print(one_patient["syndrome"])
            except Exception as e:
                print("An error occurred in {}".format(one_patient["id"]))  
            result["id"] = one_patient["id"]
            result["gold_syndrome"] = one_patient["syndrome"]
            predictions.append(result)
    #     one_patient = assemble_input(d)
    #     result, execution_times = call_different_llm(one_patient["input"])
    #     print(result["doubao_result"]["name"], result["dsr_result"]["name"], result["ds_result"]["name"], result["glm_result"]["name"])
    #     predictions.append(execution_times)
    # doubao = 0
    # dsr = 0
    # ds = 0
    # glm = 0
    # for p in predictions:
    #     doubao += p["doubao"]
    #     dsr += p["dsr"]
    #     ds += p["ds"]
    #     glm += p["glm"]
    # print("doubao:{}".format(doubao/len(predictions)))
    # print("dsr:{}".format(dsr/len(predictions)))
    # print("ds:{}".format(ds/len(predictions)))
    # print("glm:{}".format(glm/len(predictions)))
    # with open("/data/tcm/clinical_predictions_with_ids.json", 'w') as f:
    #     json.dump(predictions, f)
    # nohup python -u predict.py > predict2.log 2>&1 &