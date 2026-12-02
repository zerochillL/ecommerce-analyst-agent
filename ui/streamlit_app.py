"""Streamlit demo for the e-commerce analyst agent."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import plotly.io as pio
import streamlit as st

# Streamlit Community Cloud exposes secrets via st.secrets, not env vars.
for _key in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"):
    try:
        if _key in st.secrets and not os.getenv(_key):
            os.environ[_key] = str(st.secrets[_key])
    except Exception:
        pass

from scripts.bootstrap_data import ensure_database  # noqa: E402
from src.agent_runner import run_agent  # noqa: E402


def run_agent_sync(question: str, role: str) -> dict:
    return asyncio.run(run_agent(question, role=role))

st.set_page_config(
    page_title="E-commerce Analyst Agent",
    page_icon="📊",
    layout="wide",
)

if not (ROOT / "data" / "retail.duckdb").exists():
    st.title("📊 E-commerce Analyst Agent")
    st.warning("首次运行需要下载并构建数据（约 45MB，1–3 分钟）。")
    if st.button("下载并构建数据"):
        with st.spinner("正在下载 UCI 数据并构建 DuckDB..."):
            ensure_database()
        st.rerun()
    st.stop()

EXAMPLES = [
    "2011 年总 GMV 是多少？",
    "近 12 个月每月 GMV 趋势，画折线图。",
    "2011 年销售额 Top 10 的国家，画柱状图。",
    "取消单占比和退款率是多少？",
    "2011 年销售额最高的 10 个商品是什么？",
]


def render_tools(tools: list[dict]) -> None:
    if not tools:
        return
    with st.expander("查看工具调用"):
        for item in tools:
            if item["phase"] == "start":
                st.markdown(f"**调用 `{item['tool']}`**")
                st.json(item["input"])
            else:
                st.markdown(
                    f"**`{item['tool']}` 返回** "
                    f"{'❌ 错误' if item.get('is_error') else '✅'}"
                )
                st.code(item.get("output", "")[:2000])


st.title("📊 E-commerce Analyst Agent")
st.caption(
    "基于 OpenHarness + DuckDB 的电商运营分析 Agent。"
    "数据：UCI Online Retail II，106 万行真实交易。"
)

role = st.sidebar.selectbox(
    "Role (RBAC demo)",
    ["manager", "uk_analyst"],
    help="manager: all countries; uk_analyst: United Kingdom only",
)
if role == "uk_analyst":
    st.info("当前角色：UK analyst，只能查询 `sales_uk` / `transactions_uk`，越权 SQL 会被工具层拒绝。")

with st.sidebar:
    st.caption(f"当前角色：`{role}`")
    st.subheader("示例问题")
    for i, example in enumerate(EXAMPLES):
        if st.button(example, key=f"example_{i}", use_container_width=True):
            st.session_state.pending_prompt = example

    st.divider()
    st.markdown(
        """
        **技术栈**

        - OpenHarness：Agent Loop / Tool Registry / Permission
        - DuckDB：列式分析引擎
        - Plotly：图表
        - DeepSeek：OpenAI-compatible 模型
        """
    )
    if st.button("清空对话", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        for figure in message.get("figures", []):
            st.plotly_chart(pio.from_json(figure), use_container_width=True)
        render_tools(message.get("tools", []))
        if message.get("usage"):
            st.caption(message["usage"])

prompt = st.chat_input("问一个业务问题，例如：2011 年总 GMV 是多少？")
if "pending_prompt" in st.session_state:
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Agent 正在查库、计算、画图..."):
            result = run_agent_sync(prompt, role)
        st.markdown(result["answer"])
        for figure in result["figures"]:
            st.plotly_chart(pio.from_json(figure), use_container_width=True)
        render_tools(result["tools"])
        if result["usage"]:
            st.caption(result["usage"])

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result["answer"],
            "figures": result["figures"],
            "tools": result["tools"],
            "usage": result["usage"],
        }
    )
