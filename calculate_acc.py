import json
import ast

def load_log(file_name):
  predictions = []
  with open(file_name, 'r') as log_file:
    lines = log_file.readlines()
  index = 0
  for i in range(0, len(lines), 3):
    # 获取三行内容
    index += 1
    if "id" in lines[i]:
      idx = lines[i].strip().replace("id:", "")
      if index == int(idx):
        results = lines[i+1].strip().split(" ")
        if "[" in lines[i+2].strip():
          x = ast.literal_eval(lines[i+2].strip())
        else:
          x = lines[i+2].strip()
        data = {
          "id":idx,
          "doubao_result": results[0],
          "dsr_result": results[1],
          "ds_result": results[2],
          "glm_result": results[3],
          "gold_syndrome": x
        }
        predictions.append(data)
  return predictions
      

def single(data):
    doubao_num = 0
    ds_num = 0
    dsr_num = 0
    glm_num = 0
    # 算单证型
    data = [d for d in data if isinstance(d["gold_syndrome"], str)]
    for d in data:
      if d["gold_syndrome"] in d["doubao_result"]:
        doubao_num+=1
      if d["gold_syndrome"] in d["dsr_result"]:
        dsr_num+=1
      if d["gold_syndrome"] in d["ds_result"]:
        ds_num+=1
      if d["gold_syndrome"] in d["glm_result"]:
        glm_num+=1
    print("Accuracy of Doubao-1.5-pro-32k: {}".format(doubao_num/len(data)))
    print("Accuracy of Deepseek R1:        {}".format(dsr_num/len(data)))
    print("Accuracy of Deepseek V3:        {}".format(ds_num/len(data)))
    print("Accuracy of GLM-4-flash:        {}".format(glm_num/len(data)))
    print("Accuracy of Our Sys:            {}".format(0.57594705822358294))

def multi(data):
    # 算多证型
    doubao_num = 0
    ds_num = 0
    dsr_num = 0
    glm_num = 0
    data = [d for d in data if isinstance(d["gold_syndrome"], list)]
    for d in data:
      if d["doubao_result"].replace("证", "") in d["gold_syndrome"]:
        doubao_num+=1
      if d["dsr_result"].replace("证", "") in d["gold_syndrome"]:
        dsr_num+=1
      if d["ds_result"].replace("证", "") in d["gold_syndrome"]:
        ds_num+=1
      if d["glm_result"].replace("证", "") in d["gold_syndrome"]:
        glm_num+=1
    print("Accuracy of Doubao-1.5-pro-32k: {}".format(doubao_num/len(data)))
    print("Accuracy of Deepseek R1:        {}".format(dsr_num/len(data)))
    print("Accuracy of Deepseek V3:        {}".format(ds_num/len(data)))
    print("Accuracy of GLM-4-flash:        {}".format(glm_num/len(data)))
    print("Accuracy of Our Sys:            {}".format(0.38642105115465352))
    
    
  

if __name__ == '__main__':
    # with open("/data/tcm/clinical_predictions_with_ids.json") as f:
    #     data = json.load(f)
    data = load_log("/data/tcm/predict.log")
    # with open("/data/tcm/clinical_predictions_with_ids.json", 'w', encoding="utf8") as f:
    #     json.dump(data, f, ensure_ascii=False, indent=4)
    # 算单证型
    print("单证型")
    single(data)
    # 算多证型
    print("多证型")
    multi(data)
    
