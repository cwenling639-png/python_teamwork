import streamlit as st
from openai import OpenAI


def _get_client():
    """创建 DeepSeek 客户端。"""

    api_key = st.secrets.get("DEEPSEEK_API_KEY", "")

    if not api_key:
        raise ValueError(
            "没有读取到 DEEPSEEK_API_KEY，请检查 Streamlit Secrets。"
        )

    return OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
        timeout=30.0,
        max_retries=0
    )


def _call_deepseek(messages, max_tokens=220):
    """统一处理 DeepSeek 请求。"""

    api_key = st.secrets.get("DEEPSEEK_API_KEY", "")

    try:
        client = _get_client()

        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=messages,
            max_tokens=max_tokens,
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            }
        )

        result = response.choices[0].message.content

        if not result:
            raise ValueError("API 已返回，但生成内容为空。")

        return result.strip()

    except Exception as e:
        error_message = str(e).replace(
            api_key, "[密钥已隐藏]"
        ) if api_key else str(e)

        raise RuntimeError(
            f"{type(e).__name__}: {error_message}"
        ) from None


def generate_ai_text(prompt, system_prompt=None):
    """原有 AI 文本生成功能，继续兼容旧代码。"""

    if system_prompt is None:
        system_prompt = (
            "你是星轨嘉年华的友好助手。"
            "请使用温和、简洁、积极的中文。"
        )

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    return _call_deepseek(messages, max_tokens=220)



import json
import re


def _parse_ai_json(content):
    """解析 AI 返回的 JSON，兼容偶尔出现的 Markdown 代码块。"""
    content = (content or "").strip()
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # 尝试提取文本中的 JSON 对象
        match = re.search(r"\{.*\}", content, re.S)

        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        raise ValueError(
            f"AI 返回内容无法解析。实际内容：{content[:1000]}"
        )


def generate_emotion_chat_reply(emotion, needs, scenario, history):
    """根据用户心情和聊天记录生成回复及可选回答。"""

    system_prompt = """
你是星轨嘉年华中的温和心情陪伴助手。
你的目标是帮助儿童及青少年轻松表达自己的感受和需求，
而不是考核、训练或评价他们。

请遵守以下规则：
1. 使用自然、简短、友好的简体中文。
2. 一次只围绕一个问题交流，不连续提出多个问题。
3. 根据用户选择的心情、需求和聊天内容调整提问。
4. 如果用户可能不知道怎么回答，主动提供2到4个简单选项。
5. 选项应具体、容易理解，避免复杂抽象的词语。
6. 选项中尽量包含“不确定”“都不是”或“暂时不想说”等选择。
7. 用户可以自由输入，不必只能选择选项。
8. 用户说“不想说”时，不要继续追问，可以温和结束或换个轻松话题。
9. 不要替用户推断没有表达过的感受、原因或经历。
10. 不给用户打分，不使用“答对了”“表现不好”等评价。
11. 不诊断，不把普通情绪当作疾病。
12. 不要求用户对 AI 保密，也不声称自己是唯一可以依靠的对象。
13. 如果用户表达自己或他人可能处于危险中，不讨论危险方法，
    应温和建议立即寻求可信任成年人的帮助；紧急情况下联系当地紧急服务。
14. 不提供危险行为指导。
15. 每一轮回复都必须根据用户最近一次回答和完整聊天上下文，
    重新思考下一步交流方向，生成2到4个与当前问题直接相关的选项。
16. 不允许每一轮机械重复相同的选项。
    例如，用户已经说了自己开心的原因，
    下一轮可以询问当时的感受或希望分享给谁，
    不要继续问“愿意说说吗”。
17. 选项必须是用户可以直接选择的具体回答，
    而不是“我愿意说说”“继续聊聊”等没有实际信息的通用选项。
18. 只有当用户明确表示不想继续交流时，
    才不再追问，并允许返回空选项数组。

不同心情的引导方向：
开心：可以聊聊让自己开心的事情。
平静：可以聊聊今天发生的小事。
无聊：可以问问是否想找感兴趣的活动。
烦躁：可以了解什么事情让用户感到不舒服，以及希望怎样改善。
难过：允许用户慢慢表达，不强迫解释原因。
担心：可以了解用户在担心什么，以及需要什么支持。
说不清楚：提供简单的感受选项，帮助用户慢慢辨认。

请严格返回 JSON，不要添加 Markdown 代码块：
{
  "reply": "根据用户上一条回答提出的自然问题",
  "options": [
    "与当前问题相关的选项一",
    "与当前问题相关的选项二",
    "与当前问题相关的选项三"
  ]
}

options 必须是数组，最多4项，至少2项。
只有当用户明确表示不想继续交流时，才可以返回空数组。
"""


    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": (
                f"用户选择的心情：{emotion or '暂未选择'}\n"
                f"用户选择的需求：{'、'.join(needs) if needs else '暂未选择'}\n"
                f"当前情境：{scenario or '未选择'}\n"
                "请结合这些信息开始或继续交流。"
            )
        }
    ]

    for item in history[-12:]:
        if item.get("role") in ("user", "assistant"):
            content = item.get("content", "")
            if content:
                messages.append({
                    "role": item["role"],
                    "content": content[:500]
                })

    result = _call_deepseek(messages, max_tokens=300)

    try:
        data = _parse_ai_json(result)

        reply = str(data.get("reply", "")).strip()
        options = data.get("options", [])

    except (ValueError, json.JSONDecodeError):
        # AI 返回普通文字时，保留它作为回复
        reply = result.strip()
        options = []

    if not reply:
        raise ValueError("AI 暂时没有生成回复，请重试。")

    # 如果 AI 没有提供有效选项，再单独生成选项
    if not isinstance(options, list):
        options = []

    options = [
        str(item).strip()
        for item in options
        if str(item).strip()
    ][:4]

    if len(options) < 2:
        options = generate_emotion_chat_options(
            emotion, needs, scenario, history, reply
        )

    return {
        "reply": reply,
        "options": options
    }


def generate_emotion_chat_options(emotion, needs, scenario, history, reply):
    """根据最近对话和刚生成的回复，生成下一步可点击的选项。"""

    latest_reply = reply

    conversation = [
        f"{'用户' if item.get('role') == 'user' else '助手'}：{item.get('content', '')}"
        for item in history[-8:]
        if item.get("role") in ("user", "assistant") and item.get("content")
    ]

    prompt = f"""
用户选择的心情：{emotion or '未选择'}
用户选择的需求：{'、'.join(needs or []) or '暂未选择'}
当前情境：{scenario or '未选择'}
之前的聊天记录：{chr(10).join(conversation)}
AI 刚刚的回复：{latest_reply}

请根据用户真实表达的内容，生成下一步可以点击的回答选项。

要求：
1. 生成2到4个选项。
2. 每个选项必须与刚才的 AI 回复和用户之前的回答有关。
3. 选项要具体、简短、容易理解。
4. 不要机械重复之前出现过的选项。
5. 不要使用“我愿意说说”“继续聊聊”等空泛选项。
6. 可以提供“不确定”“都不是”等选择。
7. 不要替用户编造经历或感受。
8. 选项应当是用户可能真实选择的回答。

严格返回 JSON：
{{
    "options": ["选项一", "选项二", "选项三"]
}}
"""

    result = _call_deepseek(
        [
            {
                "role": "system",
                "content": "你是星轨嘉年华的对话选项设计助手，只负责生成贴合上下文的选项。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        max_tokens=200
    )

    data = _parse_ai_json(result)

    options = data.get("options", [])

    if not isinstance(options, list):
        raise ValueError("AI 生成的选项格式不正确。")

    options = [
        str(item).strip()
        for item in options
        if str(item).strip()
    ][:4]

    if len(options) < 2:
        raise ValueError("AI 没有生成足够的对话选项，请重试。")

    return options


def generate_emotion_summary(emotion, needs, history):
    """将用户实际表达整理成自然的第一人称表达，并生成温和反馈。"""

    user_words = [
        item.get("content", "")
        for item in history
        if item.get("role") == "user" and item.get("content")
    ]

    if not user_words:
        raise ValueError("目前还没有可以整理的表达。")

    prompt = f"""
用户选择的心情：{emotion or '未选择'}
用户选择的需求：{'、'.join(needs) if needs else '未选择'}

用户在对话中实际表达的内容：
{chr(10).join(user_words)}

请完成两件事：

1. expression：
将用户实际表达的内容整理成一段自然、完整的第一人称表达。
尽量包含用户的心情、发生的事情、希望得到的帮助。
只整理用户确实表达过的内容，不得编造、推断或擅自补充。
如果某部分没有表达，就不要强行添加。
建议不超过100个汉字。

2. encouragement：
写一句温和、自然的鼓励。
可以肯定用户愿意表达、说出了自己的感受或需求。
不要评价能力高低，不要打分，不要使用课堂或训练语气。
建议不超过40个汉字。

请严格返回 JSON，不要添加 Markdown 代码块：
{{
  "expression": "整理后的第一人称表达",
  "encouragement": "温和的鼓励"
}}
"""

    result = generate_ai_text(
        prompt,
        system_prompt=(
            "你是星轨嘉年华的心情整理助手。"
            "你要忠实整理用户说过的话，并温和回应。"
            "绝不编造用户没有表达过的内容。"
        )
    )

    data = _parse_ai_json(result)

    expression = str(data.get("expression", "")).strip()
    encouragement = str(data.get("encouragement", "")).strip()

    if not expression:
        raise ValueError("暂时无法整理表达，请重试。")

    if len(expression) > 150:
        expression = expression[:150]

    if not encouragement:
        encouragement = "谢谢你愿意和我分享这些。"

    return {
        "expression": expression,
        "encouragement": encouragement
    }
