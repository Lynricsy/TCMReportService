import json
from config import func_of_organs, call_llm
import re
import time
import concurrent.futures

service_provider = "qwen"

_JSON_FENCE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)
# strict=False：容忍模型在字符串里直接写换行
_JSON_DECODER = json.JSONDecoder(strict=False)

def parse_markdown_json(markdown_text):
    """
    从模型回复中解析出 JSON 对象或列表，不改动其中的文字内容。
    取 ```json 代码块内的内容（没有代码块则用全文），从第一个 { 或 [ 开始解析；
    失败时把 \\" 还原为 " 再试一次。都解析不出时返回 False，由调用方回退为模型原文。
    """
    if not isinstance(markdown_text, str):
        return False
    match = _JSON_FENCE.search(markdown_text)
    text = match.group(1) if match else markdown_text
    for candidate in (text, text.replace('\\"', '"')):
        starts = [i for i in (candidate.find("{"), candidate.find("[")) if i != -1]
        if not starts:
            continue
        try:
            return _JSON_DECODER.raw_decode(candidate, min(starts))[0]
        except json.JSONDecodeError:
            continue
    return False

def assemble_input(answer, face, tongue, pulse):
    """
    answer:问诊单答案, 不可以为空
    face:面诊结论 tongue:舌诊结论 pulse:脉象结论 三者均可以为空
    功能: 将提供的所有信息组装成一个完整的输入
    """
    base_content = ''
    if answer!="None":
        base_content = "临床表现:[{}]\n".format(answer)
    if face!="None":
        face = face.replace("_", ",")
        base_content += "面诊结论:{}\n".format(face)
    if tongue!="None":
        tongue = tongue.replace("_", ",")
        base_content += "舌诊结论:{}\n".format(tongue)
    if pulse!="None":
        # 处理脉诊数据，将其转换为易读格式
        if "*" in pulse:  # 如果包含左右手数据
            left_hand, right_hand = pulse.split("*")
            left_positions = left_hand.split("_")
            right_positions = right_hand.split("_")
            
            readable_pulse = "左手："
            positions = ["寸部", "关部", "尺部"]
            for i, pos in enumerate(left_positions):
                if i < len(positions):
                    readable_pulse += f"{positions[i]}({pos})，"
            
            readable_pulse = readable_pulse.rstrip("，") + "；右手："
            
            for i, pos in enumerate(right_positions):
                if i < len(positions):
                    readable_pulse += f"{positions[i]}({pos})，"
            
            readable_pulse = readable_pulse.rstrip("，")
        else:  # 如果只有一组数据（假设为左手）
            positions = pulse.split("_")
            readable_pulse = ""
            pos_names = ["寸部", "关部", "尺部"]
            for i, pos in enumerate(positions):
                if i < len(pos_names):
                    readable_pulse += f"{pos_names[i]}({pos})，"
            
            readable_pulse = readable_pulse.rstrip("，")
        
        base_content += "脉象结论:{}\n".format(readable_pulse)
    return base_content

def five_organs(organ, answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """ \n结合上述信息分别分析患者{}的疾病风险。
以json格式输出答案:
{{"result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种, "risk": 介绍患者{}部位面临的疾病风险}} 
    """.format(organ, organ)
    data = call_llm(service_provider, "doubao", user_content + prompt)
    x = parse_markdown_json(data)
    if isinstance(x, dict):
        x["organ"] = organ
        x["func_of_organ"] = func_of_organs[organ]
        return x
    # 解析失败或结构不对时，把模型原文放进 result，保留脏腑信息
    return {"result": data, "organ": organ, "func_of_organ": func_of_organs[organ]}

def season_guide(season, answer, face, tongue, pulse):
    # season: 春季夏季秋季冬季
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = "\n结合上述患者信息和季节特点, 给患者提供一段在{}的调养指南。仅返回一个段落即可。".format(season)
    return call_llm(service_provider, "qwenNoJson", user_content + prompt)

def recommend_food(answer, face=None, tongue=None, pulse=None):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = "\n结合上述患者提供的信息并根据食物属性给出一段饮食建议:适宜吃什么和不适宜吃什么。仅返回一个段落即可。"
    return call_llm(service_provider, "qwenNoJson", user_content + prompt)

def recommend_recipe(timing, answer, face, tongue, pulse):
    # timing: 早餐、午餐、晚餐
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息为其推荐3份{}食谱
请返回一个list对象, 其中每个元素是一个dict对象, 代表一个食谱, 以json格式输出答案: 
[{{"name": 食谱名称, "reason": 本菜单的营养价值和适宜人群}},]
    """.format(timing)
    data = call_llm(service_provider, "dsr", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def massage(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息推荐3个按摩穴位并介绍按摩方法、穴位所在位置、穴位的功效和穴位所属的经络
请返回一个list对象, 其中每个元素是一个dict对象, 代表一个按摩穴位, 以json格式输出答案: 
[{"name": 穴位名称, "method": 按摩方法, "locate": 穴位所在位置, "function": 穴位的功效, "jingluo": 穴位所属的经络}, ]
    """
    data = call_llm(service_provider, "dsr", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def aijiu(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息推荐艾灸方案, 包括四个艾灸穴位, 操作方法, 功效, 注意事项和禁忌症
以json格式输出答案: 
{"locate": list类型, 要艾灸的四个穴位, 
"method": str类型, 操作方法, 
"function": str类型, 功效, 
"notice": list类型, 每个元素是一条注意事项, 一共四条,
"reject": list类型, 艾灸禁忌, 每个元素表示一类不宜艾灸的人群或疾病, 一共四类}
    """
    data = call_llm(service_provider, "dsr", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def cupping(answer, face=None, tongue=None, pulse=None):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息推荐拔罐方案, 包括四个拔罐区域, 操作方法, 功效, 注意事项和禁忌症
以json格式输出答案: 
{"locate": list类型, 要拔罐的四个穴位, 
"method": str类型, 操作方法, 
"function": str类型, 功效, 
"notice": list类型, 每个元素是一条注意事项, 一共四条,
"reject": list类型, 拔罐禁忌, 每个元素表示一类不宜拔罐的人群或疾病, 一共四类}
    """
    data = call_llm(service_provider, "dsr", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def scrape(answer, face=None, tongue=None, pulse=None):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息推荐刮痧方案, 包括四个刮痧区域, 操作方法, 功效, 注意事项和禁忌症
以json格式输出答案: 
{"locate": list类型, 要刮痧的四个穴位, 
"method": str类型, 操作方法, 
"function": str类型, 功效, 
"notice": list类型, 每个元素是一条注意事项, 一共四条,
"reject": list类型, 刮痧禁忌, 每个元素表示一类不宜刮痧的人群或疾病, 一共四类}
    """
    data = call_llm(service_provider, "doubao", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def sports(answer, face=None, tongue=None, pulse=None):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息推荐一种中式运动, 包括养生功效, 运动时间和注意事项。注意不要推荐舞龙舞狮或功夫。
以json格式输出答案: 
{"name": str类型, 运动名称, 比如五禽戏、太极拳, 
"function": str类型, 养生功效, 
"timing":str类型, 运动时间, 介绍每周运动几次，每次持续多长时间, 间隔休息多久, 
"notice": list类型, 每个元素是一条注意事项, 一共四条}
    """
    data = call_llm(service_provider, "qwent", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def knowledge(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = "\n结合上述患者提供的信息和中医理论给出一段中医知识:介绍在中医理论中患者的发病原因和治疗原理。仅返回一个段落即可。"
    return call_llm(service_provider, "qwenNoJson", user_content + prompt)

def pressure(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者精神压力。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def blood(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者心血管功能。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def shock(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者中风的风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def bone(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者骨质疏松症风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def lung(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者肺结节风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def breast(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者乳腺结节风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def thyroid(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者甲状腺结节风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def liver(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    prompt = """\n结合上述患者提供的信息评估患者脂肪肝风险。\n以json格式输出答案: \n{"reason": 解释评估过程, "result": 评估结果, [高风险，中度风险，轻度风险，无风险]中的一种} """
    data = call_llm(service_provider, "ds", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def tongue_descibe(tongue):
    prompt = "舌诊结论:{}\n针对患者的舌诊结论提供一段通俗易懂的解释。仅返回一个段落即可。".format(tongue)
    return {"tongue_des": call_llm(service_provider, "qwenNoJson", prompt)}

def get_constitution(answer, face, tongue, pulse):
    user_content = assemble_input(answer, face, tongue, pulse)
    constitutions = ["平和质","气虚质","阳虚质","阴虚质","痰湿质","湿热质","血瘀质","气郁质","特禀质"]
    prompt = """\n已知九种中医体质:{}
结合上述信息评估患者属于哪类体质, 可以是一种或多种。
请返回一个list对象, 其中每个元素是一个dict对象, 代表患者所属于的一类体质, 以json格式输出答案: (每一项都是一个字符串，不要返回列表)
[{{"constitution": 患者所属体质, "intro": 体质概述, "sys":主要特征表现, "reason": 体质偏颇的原因及产生机理, "risk": 体质失调预警及风险}}, ]
    """.format(constitutions)
    data = call_llm(service_provider, "dsr", user_content + prompt)
    x = parse_markdown_json(data)
    if x != False:
        return x
    else:
        return data

def handle_key_name(sample):
    """
    把题目列表统一为 [{"question": ..., "option": ...}]，模型偶尔写成 options 也一并兼容。
    结构不符（不是列表、元素不是对象、缺题干或选项）时返回 None，由调用方回退为模型原文。
    """
    if not isinstance(sample, list):
        return None
    result = []
    for d in sample:
        if not isinstance(d, dict) or "question" not in d:
            return None
        option = d["options"] if "options" in d else d.get("option")
        if option is None:
            return None
        result.append({"question": d["question"], "option": option})
    return result

def parse_questions(data):
    """解析问诊题回复；解析失败或结构不符时返回模型原文，与其他接口的兜底方式一致"""
    questions = handle_key_name(parse_markdown_json(data))
    return questions if questions is not None else data


def add_none_option(json_data):
    """
    在每个问题的选项列表末尾添加"无上述表现"选项
    
    参数：
    json_data: list类型，包含问诊问题和选项的json对象
    
    返回值：
    list类型，添加了"无上述表现"选项的json对象
    """
    if not json_data or not isinstance(json_data, list):
        return json_data
        
    for item in json_data:
        if "option" in item and isinstance(item["option"], list):
            if "无上述表现" not in item["option"]:
                item["option"].append("无上述表现")
    
    return json_data

def single_option(face, tongue, pulse, age, gender):
    user_content = assemble_input(None, face, tongue, pulse)
    prompt = """假设你是一名老中医，请你根据患者检查结果，生成3个用来让患者回答的问诊单选题, 从而获取除检查结果之外的其他信息。\n
<检查结果>
{}年龄:{}, 性别:{}
</检查结果>
生成单选题的要求:
1.每个选择题有各自的侧重点，三个问题分别围绕"睡眠","胃口","排便"这三个方面来询问 
2.每个选择题包含4个选项ABCD, 不可以询问检查结果中已经涉及的内容。
3.每个选项中不要出现1.2.3或者ABCD之类的序号。
4.选项中要有一个表达“该项正常”的选项,但是注意不要有多个这种选项。
请返回一个list对象, 包含3个dict对象, 其中每个元素代表一组问题和选项, 以json格式输出答案: 
[{{"question": str类型, 单选题题干, "option": list类型,每个元素是一个选项,共四个元素}}, ]""".format(user_content, age, gender)
    return parse_questions(call_llm(service_provider, "qwentTurbo", prompt))
    
def single_option_analyze(single_options, single_answers):
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        prompt = """请根据选择题（单选题）和用户选择的答案，将这些选择题得到的结果用几句话讲述出来，比如：
        提问了xxx，用户回答xxx。(不必讲出所有选项，只说用户选择的即可)
        选择题：{},用户的答案：{}
        回复格式：[{{"result": str类型，对问答的讲述}}]""".format(single_options, single_answers)
        
        data = call_llm(service_provider, "qwent", prompt)
        
        x = parse_markdown_json(data)
        if x != False:
            logger.debug("解析JSON成功: %s", x)
            return x
        else:
            logger.warning("解析JSON失败，返回默认结果")
            # 返回默认结果
            default_result = []
            for i, (question, answer) in enumerate(zip(single_options, single_answers)):
                if isinstance(question, dict) and 'question' in question and 'option' in question:
                    q_text = question['question']
                    default_result.append({"result": f"提问了{q_text}，用户回答{answer}。"})
                else:
                    default_result.append({"result": f"用户回答了第{i+1}个问题，答案是{answer}。"})
            return default_result
    except Exception as e:
        logger.error("分析单选题答案失败: %s", str(e))
        # 返回一个简单的默认结果
        return [{"result": "用户回答了问诊问题。"}]


def multi_option(face, tongue, pulse, age, gender):
    user_content = assemble_input(None, face, tongue, pulse)
    prompt = """假设你是一名老中医，请你根据患者检查结果和已有的问诊单选题，生成3个用来让患者回答的问诊多选题, 从而获取除检查结果之外的其他信息。\n
<检查结果>
{}年龄:{}, 性别:{}
</检查结果>
生成多选题的要求:
1.每个多选题有各自的侧重点，分别围绕"情绪变化","精神状态","身体疼痛(肩膀,腰,腿)"这三个方面来询问 
2.每个多选题的题干不能与<问诊单选题>重复。
3.每个多选题包含4个选项, 不可以询问检查结果中已经涉及的内容。
4.每个选项中不要出现1.2.3或者ABCD之类的序号。
5.选项中要有一个表达“该项正常”的选项,但是注意不要有多个这种选项。
请返回一个list对象, 包含3个dict对象, 其中每个元素代表一组问题和选项, 以json格式输出答案: 
[{{"question": str类型, 多选题题干, "option": list类型,每个元素是一个选项,共四个元素}}, ]""".format(user_content, age, gender)
    return parse_questions(call_llm(service_provider, "qwentTurbo", prompt))
    
def gender_question(face, tongue, pulse, age, gender):
    user_content = assemble_input(None, face, tongue, pulse)
    if gender=="女":
        gender="妇"
    prompt = """假设你是一名老中医，请你根据患者检查结果，生成2个用来让患者回答的问诊单选题, 从而获取除检查结果之外的其他信息。\n
<检查结果>
{}年龄:{}
</检查结果>
生成多选题的要求:
1.单选题围绕{}科相关症状来询问
2.每个单选题包含4个选项ABCD, 不可以询问检查结果中已经涉及的内容。
3.每个选项中不要出现1.2.3或者ABCD之类的序号。
4.选项中要有一个表达“该项正常”的选项,但是注意不要有多个这种选项。
5.注意患者年龄：{}，请根据患者年龄选择合适的问诊问题。
女性问题: 经期问题,50岁以上不用问,但是白带问题不受年龄限制。更年期问题,45岁以上开始问,56岁以上不再询问。这个年龄区间内优先问更年期问题。不在45-56岁区间内，一定不要问更年期问题！
男性问题: 生理问题,64岁以后不用问,但是前列腺问题不受年龄限制。
6.优先问这些问题:女性=[经期，更年期，白带] 男性=[生理，前列腺]
请返回一个list对象, 包含2个dict对象, 其中每个元素代表一组问题和选项, 以json格式输出答案: 
[{{"question": str类型, 单选题题干, "option": list类型,每个元素是一个选项,共四个元素}}, ]""".format(user_content, age, gender, age)
    if int(age)<=12:
        return []
    return parse_questions(call_llm(service_provider, "qwenTurbo", prompt))

def question_generation(face, tongue, pulse, age, gender):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        # 提交任务并获取结果
        gender_question_exe = executor.submit(gender_question, face, tongue, pulse, age, gender)
        single_option_exe = executor.submit(single_option, face, tongue, pulse, age, gender) 
        multi_option_exe = executor.submit(multi_option, face, tongue, pulse, age, gender)
        gender_question_result = gender_question_exe.result()
        single_option_result = single_option_exe.result()
        multi_option_result = multi_option_exe.result()
        return {
            "single_option":single_option_result, # 单选题3个, 一次给几个选项？
            "multi_option":multi_option_result, # 多选题3个, 最多同时选几个选项？
            "gender_question": gender_question_result, #性别相关问题2个, if age<=12 return None
            "age": age,
            "gender": gender
        }

def organ_analysis(answer, face, tongue, pulse):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        ganzang_exe = executor.submit(five_organs, "肝脏", answer, face, tongue, pulse)
        xinshen_exe = executor.submit(five_organs, "心(神)", answer, face, tongue, pulse)
        piwei_exe = executor.submit(five_organs, "脾胃", answer, face, tongue, pulse)
        fei_exe = executor.submit(five_organs, "肺", answer, face, tongue, pulse)
        shenzang_exe = executor.submit(five_organs, "肾脏", answer, face, tongue, pulse)
        data1 = ganzang_exe.result()
        data2 = xinshen_exe.result()
        data3 = piwei_exe.result()
        data4 = fei_exe.result()
        data5 = shenzang_exe.result()
        return [data1, data2, data3, data4, data5]

def get_solution(season, answer, face, tongue, pulse):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        # 提交任务并获取结果
        season_guide_exe = executor.submit(season_guide, season, answer, face, tongue, pulse)
        recommend_food_exe = executor.submit(recommend_food, answer, face, tongue, pulse)
        recommend_recipe_breakfast_exe = executor.submit(recommend_recipe, "早餐", answer, face, tongue, pulse)
        recommend_recipe_lunch_exe = executor.submit(recommend_recipe, "午餐", answer, face, tongue, pulse)
        recommend_recipe_night_exe = executor.submit(recommend_recipe, "晚餐", answer, face, tongue, pulse)
        aijiu_exe = executor.submit(aijiu, answer, face, tongue, pulse)
        massage_exe = executor.submit(massage, answer, face, tongue, pulse)
        cupping_exe = executor.submit(cupping, answer, face, tongue, pulse)
        scrape_exe = executor.submit(scrape, answer, face, tongue, pulse)
        sports_exe = executor.submit(sports, answer, face, tongue, pulse)
        knowledge_exe = executor.submit(knowledge, answer, face, tongue, pulse)
        # 获取函数执行结果
        season_guide_result = season_guide_exe.result()
        recommend_food_result = recommend_food_exe.result()
        recommend_recipe_breakfast_result = recommend_recipe_breakfast_exe.result()
        recommend_recipe_lunch_result = recommend_recipe_lunch_exe.result()
        recommend_recipe_night_result = recommend_recipe_night_exe.result()
        aijiu_result = aijiu_exe.result()
        massage_result = massage_exe.result()
        cupping_result = cupping_exe.result()
        scrape_result = scrape_exe.result()
        sports_result = sports_exe.result()
        knowledge_result = knowledge_exe.result()
        return {
            "info": assemble_input(answer, face, tongue, pulse),
            "season_guide": season_guide_result,
            "recommend_food": recommend_food_result,
            "recommend_recipe_breakfast": recommend_recipe_breakfast_result,
            "recommend_recipe_lunch": recommend_recipe_lunch_result,
            "recommend_recipe_night": recommend_recipe_night_result,
            "aijiu": aijiu_result,
            "massage": massage_result,
            "cupping": cupping_result,
            "scrape": scrape_result,
            "sports": sports_result,
            "knowledge": knowledge_result
        }
    
def risk_analysis(answer, face, tongue, pulse):
    with concurrent.futures.ThreadPoolExecutor() as executor:
        pressure_exe = executor.submit(pressure, answer, face, tongue, pulse)
        blood_exe = executor.submit(blood, answer, face, tongue, pulse)
        shock_exe = executor.submit(shock, answer, face, tongue, pulse)
        bone_exe = executor.submit(bone, answer, face, tongue, pulse)
        lung_exe = executor.submit(lung, answer, face, tongue, pulse)
        breast_exe = executor.submit(breast, answer, face, tongue, pulse)
        thyroid_exe = executor.submit(thyroid, answer, face, tongue, pulse)
        liver_exe = executor.submit(liver, answer, face, tongue, pulse)
        pressure_result = pressure_exe.result()
        blood_result = blood_exe.result()
        shock_result = shock_exe.result()
        bone_result = bone_exe.result()
        lung_result = lung_exe.result()
        breast_result = breast_exe.result()
        thyroid_result = thyroid_exe.result()
        liver_result = liver_exe.result()
        return {
            "info": assemble_input(answer, face, tongue, pulse),
            "pressure": pressure_result,
            "blood": blood_result,
            "shock": shock_result,
            "bone": bone_result,
            "lung": lung_result,
            "breast": breast_result,
            "thyroid": thyroid_result,
            "liver": liver_result,
        }

    
if __name__ == '__main__':
    with open("answers.txt", "r", encoding="utf-8") as f:
        sys = f.readlines()
    answer_txt = ""
    for s in sys:
        answer_txt += s.replace("\n", ",")
    start_time = time.time()
    # report = question_generation(face="None", tongue="白苔_薄苔_有齿痕_无点刺_无裂纹_苔不腻腐_胖大舌_燥苔_紫舌_剥苔", pulse="None", age=11, gender="女")
    report = get_solution("秋季", answer_txt, face="None", tongue="白苔_薄苔_有齿痕_无点刺_无裂纹_苔不腻腐_胖大舌_燥苔_紫舌_剥苔", pulse="None")
    end_time = time.time()
    print(end_time-start_time)
    with open('get_solution-整合.json', 'w', encoding="utf-8") as f1:
        json.dump(report, f1, ensure_ascii=False, indent=4)