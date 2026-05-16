#!/usr/bin/env python3
"""
Simple chat UI for manual testing.

Run:
    streamlit run web_app.py

Requires: pip install streamlit
"""

from __future__ import annotations

import streamlit as st

from agent import Agent
from state.slots import Phase

st.set_page_config(page_title="Payment Agent", page_icon="💳", layout="centered")
st.title("Payment Collection Agent")
st.caption("Test harness — same `Agent.next()` loop as automated evaluation.")

if "agent" not in st.session_state:
    st.session_state.agent = Agent()
    st.session_state.history: list[dict[str, str]] = []

agent: Agent = st.session_state.agent
history: list[dict[str, str]] = st.session_state.history

# Sidebar: state debug + reset
with st.sidebar:
    st.subheader("Session")
    s = agent._state
    st.write(f"**Phase:** `{s.phase.value}`")
    st.write(f"**Verified:** {s.verified}")
    st.write(f"**Account:** {s.account_id or '—'}")
    if s.verified and s.account_record:
        st.write(f"**Balance:** ₹{s.account_record.get('balance', 0):,.2f}")
    if s.transaction_id:
        st.success(f"Txn: `{s.transaction_id}`")
    if s.terminal_reason:
        st.warning(f"Closed: {s.terminal_reason}")
    st.divider()
    if st.button("New conversation", use_container_width=True):
        for key in ("agent", "history"):
            st.session_state.pop(key, None)
        st.rerun()

# Kick off with greeting on first load
if not history and s.phase == Phase.GREETING:
    reply = agent.next("Hi")
    history.append({"user": "Hi", "agent": reply["message"]})

# Chat history
for turn in history:
    with st.chat_message("user"):
        st.write(turn["user"])
    with st.chat_message("assistant"):
        st.write(turn["agent"])

user_input = st.chat_input(
    "Type a message…" if s.phase != Phase.CLOSED else "Conversation ended — reset in sidebar"
)

if user_input and s.phase != Phase.CLOSED:
    response = agent.next(user_input)
    history.append({"user": user_input, "agent": response["message"]})
    st.rerun()
elif user_input and s.phase == Phase.CLOSED:
    st.info("Conversation is closed. Click **New conversation** in the sidebar.")
