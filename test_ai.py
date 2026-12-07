
import streamlit as st
from ai_service import generate_ai_text

st.title("DeepSeek API 连接测试")

if st.button("测试 DeepSeek API", type="primary"):

    with st.spinner("正在连接 DeepSeek……"):

        try:
            result = generate_ai_text(
                "请用两句话介绍星轨嘉年华的智能兴趣推荐功能。"
            )

            st.success("API 连接成功！")
            st.write(result)

        except Exception as e:
            st.error("API 调用失败")
            st.code(str(e))
