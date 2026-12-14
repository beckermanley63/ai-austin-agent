
import os
from typing import TypedDict, List, Literal
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI


# 1. 定义状态机流转的数据结构
class AgentState(TypedDict):
    message_id: str
    business_id: str
    user_tags: List[str]
    channel: str        # 路由决策出的发送渠道（SMS / PUSH / EMAIL）
    final_copy: str     # 最终生成的触达文案
# 2.封装大模型调用与超时降级
def _call_llm_or_fallback(prompt: str,fallback: str)->str:
    api_key=os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return fallback
    try:
        llm=ChatOpenAI(
            model="deepseek-flash",
            api_key="sk-6ba723e69aab4199932f9dd46d7726bc",
            base_url="https://api.deepseek.com",
            timeout=5.0,
        )
        return llm.invoke(prompt).content.strip()
    except Exception as e:
        return f"{fallback}(降级原因{e})"


# 3. 节点一：根据用户标签决定触达渠道
def route_channel(state: AgentState) -> dict:
    tags = state.get("user_tags", [])
    if "VIP" in tags:
        channel = "SMS"       # 高价值用户走高触达率短信
    elif "STUDENT" in tags:
        channel = "PUSH"      # 学生群体走低成本 App Push
    else:
        channel = "EMAIL"
    return {"channel": channel}

# 3. 三个专属渠道的文案生成节点
def generate_sms_copy(state:AgentState)->dict:
    prompt = f"为 VIP 用户写一条关于 {state['business_id']} 的尊享短信，严格控制在30字以内，语气尊贵简洁。"
    fallback=f"【VIP短信】尊贵的会员，{state['business_id']} 专属礼遇已生效，点击优先抢购！"
    return {"final_copy": _call_llm_or_fallback(prompt, fallback)}

def generate_push_copy(state:AgentState)->dict:
    prompt = f"为学生群体写一条关于 {state['business_id']} 的 App Push 弹窗，带 emoji，活泼省钱风，40字以内。"
    fallback = f"🎉【学生专享Push】{state['business_id']} 校园特惠来袭，手慢无！"
    return {"final_copy": _call_llm_or_fallback(prompt, fallback)}

def generate_email_copy(state: AgentState) -> dict:
    prompt = f"为普通用户写一封关于 {state['business_id']} 的正式营销邮件，包含简短标题和正文，60字以内。"
    fallback = f"【邮件通知】主题：{state['business_id']} 活动邀请 | 正文：诚邀您参与本次专属活动，详情请查看官网。"
    return {"final_copy": _call_llm_or_fallback(prompt, fallback)}
# 4. 【核心新增】条件路由函数：读取 state，决定下一步去哪个分支
def decide_next_node(state:AgentState)->Literal["SMS", "PUSH", "EMAIL"]:
    return state["channel"]
# # 3. 节点二：调用大模型生成个性化文案（无 Key 或超时时自动降级为兜底模板）
# def generate_copy(state: AgentState) -> dict:
#     api_key = os.getenv("DEEPSEEK_API_KEY")
#     if not api_key:
#         fallback = f"【兜底模板-{state['channel']}】尊敬的 {state['user_tags']} 用户，您的 {state['business_id']} 专属福利已到账！"
#         return {"final_copy": fallback}

#     try:
#         llm = ChatOpenAI(
#             model="deepseek-flash",
#             api_key="sk-6ba723e69aab4199932f9dd46d7726bc",
#             base_url="https://api.deepseek.com",
#             timeout=5.0,
#         )
#         prompt = (
#             f"你是智能营销文案专家。请为标签为 {state['user_tags']} 的用户，"
#             f"针对业务 {state['business_id']}，写一条适合 {state['channel']} 渠道发送的简短中文触达文案（50字以内）。"
#         )
#         response = llm.invoke(prompt)
#         return {"final_copy": response.content.strip()}
#     except Exception as e:
#         fallback = f"【异常降级-{state['channel']}】专属活动 {state['business_id']} 火热进行中，点击查看详情！（原因: {e}）"
#         return {"final_copy": fallback}


# 4. 编排并编译状态图
builder = StateGraph(AgentState)
builder.add_node("route_channel", route_channel)
# builder.add_node("generate_copy", generate_copy)
builder.add_node("generate_sms_copy", generate_sms_copy)
builder.add_node("generate_push_copy", generate_push_copy)
builder.add_node("generate_email_copy", generate_email_copy)

builder.add_edge(START, "route_channel")
# builder.add_edge("route_channel", "generate_copy")
builder.add_conditional_edges(
    "route_channel",
    decide_next_node,
    {
        "SMS": "generate_sms_copy",
        "PUSH": "generate_push_copy",
        "EMAIL": "generate_email_copy",
    },

)
builder.add_edge("generate_sms_copy", END)
builder.add_edge("generate_push_copy", END)
builder.add_edge("generate_email_copy", END)

agent_app = builder.compile()


if __name__ == "__main__":
    # 一次性测试三条分支
    test_cases = [
        (["VIP"], "测试 VIP 走 SMS 分支"),
        (["STUDENT"], "测试 STUDENT 走 PUSH 分支"),
        (["NORMAL"], "测试普通用户走 EMAIL 分支"),
    ]
    for tags, desc in test_cases:
        res = agent_app.invoke({
            "message_id": "TEST",
            "business_id": "PROMO_1111",
            "user_tags": tags,
            "channel": "",
            "final_copy": "",
        })
        print(f"[{desc}] -> 渠道: {res['channel']} | 文案: {res['final_copy']}")
