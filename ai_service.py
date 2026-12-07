
import streamlit as st
from openai import OpenAI


def generate_ai_text(prompt):
    """调用 DeepSeek，出现错误时保留具体错误信息供排查。"""

    api_key = st.secrets.get("DEEPSEEK_API_KEY", "")

    if not api_key:
        raise ValueError(
            "没有读取到 DEEPSEEK_API_KEY，请检查 secrets.toml。"
        )

    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com",
            timeout=30.0,
            max_retries=0
        )

        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是星轨嘉年华的友好活动推荐助手。"
                        "请使用温和、简洁、积极的中文。"
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=220,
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
        # 防止异常信息意外包含密钥
        error_message = str(e).replace(api_key, "[密钥已隐藏]")
        raise RuntimeError(
            f"{type(e).__name__}: {error_message}"
        ) from None
