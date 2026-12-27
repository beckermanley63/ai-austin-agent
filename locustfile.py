
import random
import uuid
from locust import HttpUser, task, between


class GatewayStressUser(HttpUser):
    # 每个虚拟用户发完一次请求后停顿 0.05 ~ 0.1 秒，模拟高并发突刺
    wait_time = between(0.05, 0.1)

    @task
    def send_message(self):
        tags = random.choice([["VIP"], ["STUDENT"], ["NORMAL"]])
        payload = {
            "messageId": f"LOAD_{uuid.uuid4().hex[:8]}",
            "businessId": "PROMO_1111",
            "receiver": "13900139000",
            "userTags": tags,
        }
        # catch_response=True 让我们能精准区分 200 和 429
        with self.client.post(
            "/api/v1/message/send",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 429:
                # 在大盘里把 429 标记为被限流拦截，方便直接统计拦截率
                response.failure("429 Rate Limited")
            else:
                response.failure(f"Unexpected status: {response.status_code}")
