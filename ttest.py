from openai import OpenAI
import concurrent.futures

from config import Hot_URL, doubao_key


def call_doubao(user_content):
    api_key = doubao_key
    client = OpenAI(base_url=Hot_URL,api_key=api_key)
    completion = client.chat.completions.create(
        model="ep-20250220160643-7b5cr",
        messages=[
            {"role": "system", "content": """您应该始终遵循指令并输出一个有效的JSON对象。"""},
            {"role": "user", "content": user_content}
        ],
    )
    print(user_content)
    return completion.choices[0].message.content

if __name__ == '__main__':
    user_content1 = """以下是一段医患对话:
医生: {question}
患者: {answer}
请你根据对话内容, 判断患者是否含有症状列表中的1个或多个。
症状列表: {symptoms}
以json格式输出答案:
{{"has_symptoms": list对象, 患者含有的所有出现在症状列表中的症状}}"""

    user_content2 = """请提取患者表达中的中医证候信息:
患者表达: {answer}
患者表达中可能包含1个或多个中医证候, 请返回一个list对象, 每个元素代表一个证候。以json格式输出答案:
[{{"name": str对象, 证候名称, "part": str对象, 发病部位, "gender", int对象, 取值为012三个数的其中之一。0表示该证候不区分性别, 1表示该证候只有男性患者会得, 2表示该证候只有女性患者会得}}, ]"""
    x = call_doubao(user_content1.format(question="您是否患有心脾两虚或气血亏虚症状?", answer="我经常感到气血亏虚", symptoms=["心脾两虚","气血亏虚","虚寒痢","气虚-脾气虚"]))
    print(x)
    y = call_doubao(user_content2.format(answer="我最近皮肤暗淡无光、牙龈萎缩、面色苍白、容易疲劳和手脚发凉"))
    print(y)
    