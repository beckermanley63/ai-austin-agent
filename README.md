# AI Austin Agent — LangGraph 智能路由与文案引擎

> 🚀 **配套 Java 网关主仓库：** [ai-austin-gateway](https://github.com/beckermanley63/ai-austin-gateway)（Spring Boot 3 / Redis Lua 限流 / Kafka / MyBatis / 责任链与策略模式）

本项目为全渠道 AI 触达网关的 Python 决策与压测模块，负责消费 Kafka 任务、基于 **LangGraph 条件分支边**动态路由渠道文案并回传结果。

## 核心文件说明

- `agent_graph.py`：LangGraph 状态机，通过 `add_conditional_edges` 将 `VIP / STUDENT / NORMAL` 标签路由至 `SMS / PUSH / EMAIL` 专属节点，内置 LLM 5s 超时降级模板。
- `consumer.py`：Kafka 消费与回传服务，关闭自动提交并在回传 `ai-dispatch-result` 后手动 `commit()` Offset（At-Least-Once）。
- `test_agent_graph.py`：`pytest` 参数化单元测试，使用 `monkeypatch` 隔离外部 API 依赖。
- `locustfile.py`：Locust 并发压测脚本，用于验证 Java 网关 Redis Lua 限流与 P95/P99 延迟。

## 快速运行

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 运行消费引擎（可选配置 export DEEPSEEK_API_KEY="your-key"）
python consumer.py

# 运行单元测试
pytest -v -p no:langsmith

# 运行 Locust 压测大盘（浏览器访问 http://localhost:8089）
locust -f locustfile.py --host=[http://127.0.0.1:8080](http://127.0.0.1:8080)
