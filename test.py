import requests, json, time

# 测试URL
url = 'http://192.168.0.228:9000/get_question'  # 请根据实际部署地址修改URL
url2 = "http://127.0.0.1:9000/tongue_desc"
# 模拟的请求数据
test_data = {
    # "season": "秋季",
    # "answer": "患者有持续头痛和失眠症状",
    "face": "面色苍白",
    "tongue": "黄苔,薄苔,苔不腻腐,瘦舌,滑苔,红舌",
    "pulse": "脉象浮数",
    "age": 10,
    "gender": "女"
}


# 发送POST请求，传递JSON数据
start_time = time.time()
response = requests.post(url, json=test_data)
end_time = time.time()
print(end_time-start_time)
# 打印返回的响应结果
if response.status_code == 200:
    with open('get_question.json', 'w', encoding="utf-8") as f1:
        json.dump(response.json(), f1, ensure_ascii=False, indent=4)
else:
    print(f"Request failed with status code: {response.status_code}")
