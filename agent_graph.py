import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI


# 1. 定义状态机流转的数据结构
class AgentState(TypedDict):
    message_id: str
    business_id: str
    user_tags: List[str]
    channel: str        # 路由决策出的发送渠道（SMS / PUSH / EMAIL）
    final_copy: str     # 最终生成的触达文案


# 2. 节点一：根据用户标签决定触达渠道
def route_channel(state: AgentState) -> dict:
    tags = state.get("user_tags", [])
    if "VIP" in tags:
        channel = "SMS"       # 高价值用户走高触达率短信
    elif "STUDENT" in tags:
        channel = "PUSH"      # 学生群体走低成本 App Push
    else:
        channel = "EMAIL"
    return {"channel": channel}


# 3. 节点二：调用大模型生成个性化文案（无 Key 或超时时自动降级为兜底模板）
def generate_copy(state: AgentState) -> dict:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        fallback = f"【兜底模板-{state['channel']}】尊敬的 {state['user_tags']} 用户，您的 {state['business_id']} 专属福利已到账！"
        return {"final_copy": fallback}

    try:
        llm = ChatOpenAI(
            model="deepseek-chat",
            api_key=api_key,
            base_url="https://api.deepseek.com",
            timeout=5.0,
        )
        prompt = (
            f"你是智能营销文案专家。请为标签为 {state['user_tags']} 的用户，"
            f"针对业务 {state['business_id']}，写一条适合 {state['channel']} 渠道发送的简短中文触达文案（50字以内）。"
        )
        response = llm.invoke(prompt)
        return {"final_copy": response.content.strip()}
    except Exception as e:
        fallback = f"【异常降级-{state['channel']}】专属活动 {state['business_id']} 火热进行中，点击查看详情！（原因: {e}）"
        return {"final_copy": fallback}


# 4. 编排并编译状态图
builder = StateGraph(AgentState)
builder.add_node("route_channel", route_channel)
builder.add_node("generate_copy", generate_copy)

builder.add_edge(START, "route_channel")
builder.add_edge("route_channel", "generate_copy")
builder.add_edge("generate_copy", END)

agent_app = builder.compile()


if __name__ == "__main__":
    # 本地独立单测
    result = agent_app.invoke({
        "message_id": "TEST_001",
        "business_id": "PROMO_1111",
        "user_tags": ["STUDENT", "PRICE_SENSITIVE"],
        "channel": "",
        "final_copy": "",
    })
    print("路由渠道:", result["channel"])
    print("生成文案:", result["final_copy"])
