import requests
import json

BASE_URL = "http://127.0.0.1:8000"  # 替换为实际服务地址和端口

def test_conversation_logic():
    url = f"{BASE_URL}/chat"
    conversation_history = ""  # 初始化对话历史为空
    
    while True:
        # 用户输入
        user_input = input("用户: ")
        if user_input.lower() == "exit":  # 退出条件
            break
        
        # 更新对话历史
        if conversation_history == "":
            conversation_history += f"用户:{user_input}#"
        else:
            conversation_history += f"用户:{user_input}#"
        
        # 发送请求
        data = {"que": conversation_history}
        print(data)
        response = requests.get(url, json=data)
        
        print("对话请求结果:")
        print("Status Code:", response.status_code)
        if response.status_code == 200:
            doctor_response = response.text
            print(f"医生: {doctor_response}")
            
            if doctor_response:
                conversation_history += f"医生:{doctor_response}#"
        else:
            print("请求失败，状态码:", response.status_code)

            #返回500，大模型内生的不稳定性导致，解决办法，重新调用一次接口
            break

if __name__ == "__main__":
    test_conversation_logic()


# nohup python diagnose.py > output.log 2>&1 &