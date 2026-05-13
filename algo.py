from datasets import Dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
import torch
import json
import jsonlines

# 调整后的数据预处理
def process_data(file_path):
    processed = []
    with jsonlines.open(file_path) as reader:
        for obj in reader:
            # 构建GLM3要求的对话格式
            text = f"[Round 1]\n问：{obj['input']}\n答：{obj['output']}"
            processed.append({"text": text})
    return processed

# 加载数据集
processed_data = process_data("train.json")
dataset = Dataset.from_dict({"text": [x["text"] for x in processed_data]})
dataset = dataset.train_test_split(test_size=0.2)

# 初始化ChatGLM3分词器
tokenizer = AutoTokenizer.from_pretrained(
    "THUDM/chatglm3-6b", 
    trust_remote_code=True,
    padding_side="right"
)

# 调整后的标记化函数
def tokenize_function(examples):
    tokenized = tokenizer(
        examples["text"],
        max_length=512,
        truncation=True,
        padding="max_length",
        return_tensors="pt"
    )
    
    # 创建labels（将输入部分的loss计算屏蔽）
    labels = tokenized["input_ids"].clone()
    # 查找"答："位置进行loss屏蔽
    answer_starts = [text.find("答：") for text in examples["text"]]
    for i, pos in enumerate(answer_starts):
        if pos == -1:
            continue
        # 将问题部分设为-100（不计算loss）
        labels[i, :pos+2] = -100  # +2包含"答："本身
        
    return {
        "input_ids": tokenized["input_ids"].squeeze(),
        "attention_mask": tokenized["attention_mask"].squeeze(),
        "labels": labels.squeeze()
    }

# 应用标记化
tokenized_dataset = dataset.map(
    tokenize_function,
    batched=True,
    remove_columns=["text"]
)

# 加载完整版ChatGLM3模型
model = AutoModelForCausalLM.from_pretrained(
    "THUDM/chatglm3-6b",
    trust_remote_code=True,
    torch_dtype=torch.bfloat16,
    device_map="auto"
)

# 配置训练参数
training_args = TrainingArguments(
    output_dir="./chatglm3-qa",
    evaluation_strategy="epoch",
    learning_rate=2e-5,
    per_device_train_batch_size=2,
    per_device_eval_batch_size=2,
    num_train_epochs=5,
    logging_steps=50,
    save_strategy="epoch",
    fp16=True,
    gradient_accumulation_steps=8,
    optim="adamw_torch"
)

# 创建Trainer
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_dataset["train"],
    eval_dataset=tokenized_dataset["test"],
    tokenizer=tokenizer
)

# 开始训练
trainer.train()

# 保存完整模型
trainer.save_model("./chatglm3-qa/final_model")
