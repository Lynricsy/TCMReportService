from flask import Flask, request
from report import get_solution, risk_analysis, get_constitution, organ_analysis, tongue_descibe, question_generation
from flask_cors import CORS


app = Flask(__name__)
CORS(app)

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

@app.route('/tongue_desc',methods=['GET', 'POST'])
def get_tongue_desc():
  info = request.get_json()
  return tongue_descibe(tongue=info["tongue"])
  
@app.route('/get_question',methods=['GET', 'POST'])
def get_question():
  info = request.get_json()
  return question_generation(face=info["face"], tongue=info["tongue"], pulse=info["pulse"], age=info["age"], gender=info["gender"])


if __name__ == '__main__':
    # app.run(host='0.0.0.0',port=8000) 
    app.run(host='0.0.0.0',port=8000) 
    # nohup python tcm_report.py > output.log 2>&1 &
    # nohup python tcm_report_new.py > new_output.log 2>&1 &




