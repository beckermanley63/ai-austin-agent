import pytest
from agent_graph import agent_app

@pytest.mark.parametrize(
    "tags,expected_channel,expected_keyword",
    [
        (["VIP"], "SMS", "VIP短信"),
        (["STUDENT", "PRICE_SENSITIVE"], "PUSH", "学生专享Push"),
        (["NORMAL"], "EMAIL", "邮件通知"),
        ([], "EMAIL", "邮件通知"),  # 边界测试：空标签默认走 EMAIL
    ]
)
def test_channel_routing_and_fallback(monkeypatch, tags, expected_channel, expected_keyword):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    result=agent_app.invoke({"message_id": "TEST_UNIT",
        "business_id": "PROMO_1111",
        "user_tags": tags,
        "channel": "",
        "final_copy": "",
    })
    assert result["channel"] == expected_channel
    assert expected_keyword in result["final_copy"]
