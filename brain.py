"""两种决策方式：关键词规则，或 DeepSeek 的多步工具调用。"""
import json
from getpass import getpass
import os

ACTIONS = {
    "observe": "查看当前位置、主人和电量。",
    "follow": "起飞并绕过障碍，飞到主人旁边悬停。每次调用跟随一次。",
    "snapshot": "悬停时记录一张模拟地图快照，未起飞时需先 follow。",
    "return_home": "返回充电座降落。",
    "land": "原地降落。",
}
TOOLS = [{"type": "function", "function": {
    "name": key, "description": desc,
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False}
}} for key, desc in ACTIONS.items()]


def connect():
    from openai import OpenAI
    key = os.getenv("DEEPSEEK_API_KEY") or getpass("DeepSeek Key（输入隐藏，直接回车取消）: ")
    key = key.strip()
    if not key:
        return None
    if not key.isascii() or not key.isprintable() or " " in key or "*" in key:
        raise ValueError("密钥格式错误")
    return OpenAI(api_key=key, base_url="https://api.deepseek.com", timeout=35, max_retries=0)


def offline(text, world, execute):
    if any(w in text for w in ("别", "不要", "不许", "禁止", "停止")):
        return "收到，这轮不动。"
    if "返航" in text or "回家" in text:
        return execute("return_home")["result"]
    if "降落" in text:
        return execute("land")["result"]
    photo = any(w in text for w in ("拍", "照相", "快照"))
    if photo or any(w in text for w in ("跟", "过来", "起飞", "找我")):
        if not world.airborne or not photo or "跟" in text or "过来" in text:
            result = execute("follow")["result"]
            if not world.airborne or not photo:
                return result
        if photo:
            return execute("snapshot")["result"]
        return "我在你旁边。"
    if "电" in text or "状态" in text or "观察" in text:
        return f"我的电量还有 {execute('observe')['battery']}%。"
    return "我在呢！试试「跟我来」「拍张照」「返航」，输入 /ai 可以切换到 DeepSeek。"


def online(client, text, persona, world, execute, history):
    prompt = (f"你是飞行灵宠浮游，性格：{persona}。只在二维模拟世界里活动。"
              "用简短自然的中文对话。只有用户要求动作才调用工具，按顺序完成多步动作。"
              "只能根据工具回执报告结果。拍照是字符地图，不能看到真实环境。"
              "若电量不足、失败或自动返航，停止尝试并解释。"
              f"当前状态：{world.state()}")
    messages = [{"role": "system", "content": prompt}, *history,
                {"role": "user", "content": text}]
    count = 0
    for _ in range(5):
        response = client.chat.completions.create(
            model="deepseek-flash", messages=messages, tools=TOOLS,
            extra_body={"thinking": {"type": "disabled"}}, max_tokens=512)
        msg = response.choices[0].message
        if not msg.tool_calls:
            answer = msg.content or "没有收到文字回复，请查看工具回执。"
            history.extend([{"role": "user", "content": text},
                            {"role": "assistant", "content": answer}])
            del history[:-12]
            return answer
        messages.append(msg)
        for call in msg.tool_calls:
            if count >= 4:
                return "本轮已到四次工具上限，请查看回执。"
            count += 1
            name = call.function.name
            if name not in ACTIONS:
                return "未知动作，已停止。"
            result = execute(name)
            if "取消" in result["result"] or "无法" in result["result"]:
                return result["result"]
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, ensure_ascii=False)})
    return "请查看本轮工具回执。"
