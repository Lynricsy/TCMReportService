from openai import OpenAI
from py2neo import Graph, Node, Relationship, NodeMatcher
from langchain_core.documents import Document
from utils import *
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from flask import Flask, request
from report import get_solution, risk_analysis, get_constitution, organ_analysis
from flask_cors import CORS
from http import HTTPStatus
import os
from collections import Counter
import torch
from transformers import AutoModel, AutoTokenizer
from transformers import T5Tokenizer, T5ForConditionalGeneration
client = OpenAI(
    api_key="ollama" ,
    base_url="http://localhost:11434/v1",
)
import json
import pdb

#连接图数据库neo4j
graph = Graph(
    host=os.getenv("NEO4J_HOST", "localhost"),
    port=int(os.getenv("NEO4J_PORT", "7687")),
    user=os.getenv("NEO4J_USER", "neo4j"),
    password=os.getenv("NEO4J_PASSWORD", ""),
    name=os.getenv("NEO4J_DATABASE", "acupkg"),
)
matcher = NodeMatcher(graph)

#加载向量化模型
embeddings=HuggingFaceEmbeddings(
        model_name="/data/ices/lwh/source/5617a9f61b028005a4858fdac845db406aefb181", model_kwargs={"device": "cuda"}
    )

#知识库加载
db=FAISS.load_local('/data/ices/lwh/source/艾灸',embeddings=embeddings,allow_dangerous_deserialization=True)
retriever = db.as_retriever(
    search_type="similarity_score_threshold",
    search_kwargs={'score_threshold': 0.3, "k":3 }
    )


os.environ['CUDA_VISIBLE_DEVICES'] = '0,1,2,3' # 默认使用0号显卡，避免Windows用户忘记修改该处
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

#BianQue模型加载
bianque_v1_model_name_or_path = "/data/ices/lwh/source/BianQue-1.0"
bianque_v1_model = T5ForConditionalGeneration.from_pretrained(bianque_v1_model_name_or_path)
bianque_v1_model.to(device)
bianque_v1_tokenizer = T5Tokenizer.from_pretrained(bianque_v1_model_name_or_path)


a=[]
b=[]
sorted_symptoms=[]
mydict={}
def find_associated_symptoms(positive_symptom_name):
    """根据阳性症状查找关联的中医症状"""
    query = """MATCH (ps:PositiveSymptom {keyword: $positive_symptom_name})-[]-(s:Symptom) RETURN s.name AS associated_symptom"""
    result = graph.run(query, positive_symptom_name=positive_symptom_name)
    
    associated_symptoms = [row["associated_symptom"] for row in result]
    return associated_symptoms

def find_associated_posisymptoms(positive_symptom_name):
    """根据阳性症状查找关联的中医症状"""
    query = """MATCH (ps:PositiveSymptom)-[]-(s:Symptom {name: $positive_symptom_name}) RETURN ps.keyword AS associated_posisymptom"""
    result = graph.run(query, positive_symptom_name=positive_symptom_name)
    associated_symptoms = [row["associated_posisymptom"] for row in result]
    return associated_symptoms


def preprocess(text):
    text = text.replace("\n", "\\n").replace("\t", "\\t")
    return text

def postprocess(text):
    return text.replace("\\n", "\n").replace("\\t", "\t")

#综合诊断函数
'''
入参：完整的问诊历史
出参：综合的诊断信息
'''
def final_diagnose(que,probabilities_str):
  docs= retriever.get_relevant_documents(que)
  res=''
  for doc in docs:
         res+=doc.page_content
  messages = [
    {'role': 'system', 'content': '你是专业的中医医生，精通各种中医，接下来请根据用户的综合情况，以及相关资料和潜在的候选的中医症候，一定请加上xx症候的可能性为xx%，一定要给出这个具体数值，给出最高的概率2或3种中医症候并给出一个相应的症候概率值（33%，65%等等）（开头句式：xx症候的可能性为xx%，）以及相应的综合调理，治疗，方剂，艾灸等方案，如果用户是在继续提问，则直接回答其相应的问题，控制在150字内'},
    {'role': 'user', 'content': '候选中医症候:(若不空 一定请加上xx症候的可能性为xx%，若为空，则直接回复用户问题)'+ str(probabilities_str) +'用户问题:'+que+'答复:'}
    ]
  response1 = client.chat.completions.create(
        model="qwen2.5:32b",
    	messages=messages )

  return response1.choices[0].message.content


# 症状抽取函数
'''
入参：病人关于症状的描述
出参：抽取出来的病人症状
'''
def extract_symptoms(que):
  global mydict,a,b
  a=[]
  b=[]
  messages = [
    {'role': 'system', 'content': '将用户的症状抽取出来，尽量抽取用户的原文词汇，结果格式为列表形式:[xx,xx,xx]，注意只要返回这个列表，列表格式是python列表，不要返回别的内容'},
    {'role': 'user', 'content': '用户问题:'+que+'抽取结果:'}
    ]
  response = client.chat.completions.create(model="qwen2.5:32b", messages=messages)
  positive_symptom_list=eval(response.choices[0].message.content)
  for item in positive_symptom_list:
      associated_symptoms = find_associated_symptoms(item)
      a.extend(associated_symptoms)
  for item in a:
      posi_symptoms = find_associated_posisymptoms(item)
      b.extend(posi_symptoms)
      mydict[item] = posi_symptoms
  global symptom_count,sorted_symptoms
  symptom_count = Counter(b)
  sorted_symptoms = sorted(symptom_count.items(), key=lambda item: item[1], reverse=True)

list5=[]

# 问诊追问函数
'''
入参：问诊历史
出参：医生追问，提供候选症状
'''
def find_other_symptoms(que):
  global sorted_symptoms,list5
  top_20_percent_count = int(len(sorted_symptoms) * 0.3)
  top_elements = sorted_symptoms[:top_20_percent_count][:8] 
  list5.extend(top_elements)
  sorted_symptoms = sorted_symptoms[top_20_percent_count:]
  messages = [
    {'role': 'system', 'content': '像个医生一样流畅的反问患者是否有候选症状里的一些症状（已经问过的症状除外，其他的所有候选症状都要问出来体现出来，让用户去进一步说出情况），问题长度20字内，询问句式样例为：除了怕冷之外，你还有大便糖稀，红肿，失眠，xx的症状吗？'},
    {'role': 'user', 'content': '候选症状（一定要显示提及出来询问用户，问过的除外）:'+ str(top_elements) +'对话历史:'+que+'医生:'}
    ]
  response1 = client.chat.completions.create(
            model="qwen2.5:32b",
    		messages=messages )
  print(top_elements)
  return response1.choices[0].message.content



probabilities = {}

#判断候选症状函数
def define_symptoms(que):
  global list5
  messages = [
    {'role': 'system', 'content': '根据对话历史判断用户包含候选症状里的哪些症状，结果格式为列表形式:[xx,xx,xx]，列表格式是python列表'},
    {'role': 'user', 'content': '候选症状:'+ str(list5) +'对话历史:'+que+'结果列表:'}
    ]

  response1 = client.chat.completions.create(
        model="qwen2.5:32b",
    	messages=messages )
  return response1.choices[0].message.content

# 多轮问诊接口
'''
入参：问诊历史
出参：医生的回答
'''
def multi_diagnose(user_history, bot_history,turns, sample=True, bianque_v2_top_p=0.7, bianque_v2_temperature=0.95, bianque_v1_top_p=1, bianque_v1_temperature=0.7):
    if len(bot_history)>0:
        context = "\n".join([f"病人：{user_history[i]}\n医生：{bot_history[i]}" for i in range(len(bot_history))])
        input_text = context + "\n病人：" + user_history[-1] + "\n医生："
    else:
        input_text = "病人：" + user_history[-1] + "\n医生："
        
    #当问诊达到设定轮次后，给出综合问诊结果
    if len(bot_history) == turns:
        global  probabilities
        response=define_symptoms(input_text)
        print(response)
        list4=eval(response)
        for key, symptoms in mydict.items():
    # 计算list1中的症状在当前症状列表中的命中数
            hit_count = sum(1 for symptom in list4 if symptom in symptoms)
    # 计算可能性概率
            probability = hit_count / len(list4)
    # 存储每个键的概率
            probabilities[key] = probability
        probabilities_str = '; '.join(f"{key}: {probability:.2f}" for key, probability in probabilities.items())
        return  final_diagnose(input_text,probabilities_str)

    #超过设定轮次，结束问诊
    if len(bot_history) > 4:
        return  final_diagnose(input_text," ")

  
    #未达到设定轮次，继续追问
    if len(bot_history)>=0 and len(bot_history)<turns:
        response =find_other_symptoms(input_text)
        return response

app = Flask(__name__)
CORS(app)

#多轮问诊接口
@app.route('/chat',methods=['GET', 'POST'])
def chat():
    inputs=[]
    outputs=[]
    que = request.get_json()['que'].split('#')
    for item in que:
       if '用户' in item :
         inputs.append(item.replace('用户:',''))
       if '医生' in item :
         if len(item)<30: 
           outputs.append(item.replace('医生:',''))    
         else:
           outputs.append(item.replace('医生:','')[:30])    
    output = multi_diagnose(inputs , outputs, 4)
    return  output

#单轮问诊接口
@app.route("/single")
def single():
  que = request.args.get('que')
  docs= retriever.get_relevant_documents(que)
  res=''
  for doc in docs[:3]:
         res+=doc.page_content
  chat_response = client.chat.completions.create(
            model="qwen2.5:32b",
    		messages=[
     		{"role": "system", "content": " 根据文档内容回答问题，80字以内"},
      		{"role": "user", "content": "问题:"+que+'文档'+res},
    		]
 		 )
  return chat_response.choices[0].message.content

@app.route('/get_solution',methods=['GET', 'POST'])
def solution():
  """
  根据患者的问诊、面诊、舌诊和脉象四大结论和指定季节, 得出四季调养指导穴位按摩，艾灸方案等内容
  输入是json格式的dict, 其中问诊结论不能为空，其余三项如果为空请置为None
  {
    "season": 春季夏季秋季冬季中的一个, 字符串
    "answer":"问诊结论",
    "face":"面诊结论",
    "tongue":"舌诊结论",
    "pulse":"脉象结论",
  }
  """
  info = request.get_json()
  return get_solution(season=info["season"], answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])
   
@app.route('/risk_analysis',methods=['GET', 'POST'])
def get_risk_analysis():
  """
  根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者精神压力、心血管等九种疾病的风险评估
  """
  info = request.get_json()
  return risk_analysis(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])

@app.route('/get_constitution',methods=['GET', 'POST'])
def constitution():
  """
  根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者所体现出的中医体质表现
  """
  info = request.get_json()
  return get_constitution(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])

@app.route('/organ_analysis',methods=['GET', 'POST'])
def organ():
  """
  根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者五脏风险
  """
  info = request.get_json()
  return organ_analysis(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])


if __name__ == '__main__':
    app.run(host='0.0.0.0',port=8000) 
    # nohup python diagnose.py > output.log 2>&1 &

