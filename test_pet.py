"""离线验收：使用真实 SDK 和模拟 HTTP 响应，不需要密钥。"""
import json
import unittest
import httpx
from openai import OpenAI
from world import World, WALL, HOME
from brain import online


class PetTests(unittest.TestCase):
    def test_trip(self):
        w = World()
        _, trip = w.run("follow")
        self.assertFalse(set(trip) & (WALL | {w.owner}))
        self.assertEqual(w.pos, (7, 1))
        w.run("snapshot")
        w.run("return_home")
        self.assertEqual((w.pos, w.battery, len(w.frames)), (HOME, 38, 1))

    def test_reserve(self):
        w = World(battery=70)
        w.run("follow")
        w.run("snapshot")
        self.assertEqual((w.pos, w.battery, w.frames), (HOME, 10, []))

    def test_model_loop(self):
        w = World()
        requests = []

        def mock(request):
            body = json.loads(request.content)
            n = len(requests)
            requests.append(body)
            if n:
                self.assertEqual(body["messages"][-1]["tool_call_id"], str(n))
            msg = {"role": "assistant", "content": None}
            if n < 2:
                msg["tool_calls"] = [{"id": str(n+1), "type": "function",
                    "function": {"name": ["follow", "snapshot"][n], "arguments": "{}"}}]
            else:
                self.assertEqual(json.loads(body["messages"][-1]["content"])["frames"], 1)
                msg["content"] = "模拟快照完成"
            return httpx.Response(200, json={"id":"test","object":"chat.completion",
                "created":0,"model":"deepseek-flash","choices":[{"index":0,
                "message":msg,"finish_reason":"tool_calls" if n < 2 else "stop"}]})

        def execute(name):
            result, _ = w.run(name)
            return dict(result=result, **w.state())

        with OpenAI(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(mock))) as client:
            answer = online(client, "跟我拍照", "好奇", w, execute, [])
        self.assertEqual((answer, len(requests), w.battery), ("模拟快照完成", 3, 68))
