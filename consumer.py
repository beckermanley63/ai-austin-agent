import json
from kafka import KafkaConsumer, KafkaProducer
from agent_graph import agent_app

BOOTSTRAP_SERVERS = ["127.0.0.1:9092"]
TASK_TOPIC = "ai-generate-task"
RESULT_TOPIC = "ai-dispatch-result"

consumer = KafkaConsumer(
    TASK_TOPIC,
    bootstrap_servers=BOOTSTRAP_SERVERS,
    group_id="ai-agent-group",
    auto_offset_reset="earliest",
    enable_auto_commit=False,
    value_deserializer=lambda m: json.loads(m.decode("utf-8")),
)

producer = KafkaProducer(
    bootstrap_servers=BOOTSTRAP_SERVERS,
    value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
)

print(f"🚀 Python AI 引擎已启动，监听 [{TASK_TOPIC}] -> 回传 [{RESULT_TOPIC}]...")

for message in consumer:
    task = message.value
    msg_id = task.get("messageId", "UNKNOWN")
    print(f"\n📩 收到任务: {msg_id} | Partition: {message.partition},Offset={message.offset}")

    # 1. LangGraph 决策与文案生成
    result = agent_app.invoke({
        "message_id": msg_id,
        "business_id": task.get("businessId", "DEFAULT"),
        "user_tags": task.get("userTags", []),
        "channel": "",
        "final_copy": "",
    })

    # 2. 组装结果并回传给 Java 端
    dispatch_payload = {
        "messageId": msg_id,
        "receiver": task.get("receiver", ""),
        "channel": result["channel"],
        "finalCopy": result["final_copy"],
    }
    producer.send(RESULT_TOPIC, value=dispatch_payload)
    producer.flush()
    print(f"   📤 已回传至 Kafka [{RESULT_TOPIC}] -> 渠道: {result['channel']}")
    consumer.commit()
    print(f"   ✅ 已手动提交 Offset={message.offset}")