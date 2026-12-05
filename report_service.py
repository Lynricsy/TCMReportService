from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from report import get_solution, risk_analysis, get_constitution, organ_analysis, tongue_descibe, question_generation
import uvicorn
from typing import Optional, Dict, Any
from request_logger import RequestLogger

app = FastAPI()
# 初始化请求记录器
request_logger = RequestLogger()

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post('/get_solution')
@app.get('/get_solution')
async def solution(request: Request):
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
    info = await request.json()
    response = get_solution(season=info["season"], answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])
    request_logger.log_request('/get_solution', info, response)
    return response
   
@app.post('/risk_analysis')
@app.get('/risk_analysis')
async def get_risk_analysis(request: Request):
    """
    根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者精神压力、心血管等九种疾病的风险评估
    """
    info = await request.json()
    response = risk_analysis(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])
    # 记录请求和响应
    request_logger.log_request('/risk_analysis', info, response)
    return response

@app.post('/get_constitution')
@app.get('/get_constitution')
async def constitution(request: Request):
    """
    根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者所体现出的中医体质表现
    """
    info = await request.json()
    response = get_constitution(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])
    # 记录请求和响应
    request_logger.log_request('/get_constitution', info, response)
    return response

@app.post('/organ_analysis')
@app.get('/organ_analysis')
async def organ(request: Request):
    """
    根据患者的问诊、面诊、舌诊和脉象四大结论, 给得出患者五脏风险
    """
    info = await request.json()
    response = organ_analysis(answer=info["answer"], face=info["face"], tongue=info["tongue"], pulse=info["pulse"])
    # 记录请求和响应
    request_logger.log_request('/organ_analysis', info, response)
    return response

@app.post('/tongue_desc')
@app.get('/tongue_desc')
async def get_tongue_desc(request: Request):
    info = await request.json()
    response = tongue_descibe(tongue=info["tongue"])
    # 记录请求和响应
    request_logger.log_request('/tongue_desc', info, response)
    return response
  
@app.post('/get_question')
@app.get('/get_question')
async def get_question(request: Request):
    info = await request.json()
    response = question_generation(face=info["face"], tongue=info["tongue"], pulse=info["pulse"], age=info["age"], gender=info["gender"])
    # 记录请求和响应
    request_logger.log_request('/get_question', info, response)
    return response

if __name__ == '__main__':
    # uvicorn.run(app, host='0.0.0.0', port=8000, log_level="warning")
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level="warning")
    # nohup python report_service.py > new_output.log 2>&1 &


