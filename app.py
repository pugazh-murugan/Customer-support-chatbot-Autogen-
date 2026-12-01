"""Streamlit frontend - 3D-styled customer support chatbot powered by AutoGen agents."""
from __future__ import annotations

import asyncio
import json
import os
import re
import traceback

import streamlit as st
from autogen_agentchat.base import TaskResult
from autogen_agentchat.messages import (
    ModelClientStreamingChunkEvent,
    TextMessage,
    ToolCallExecutionEvent,
    ToolCallRequestEvent,
)
from dotenv import load_dotenv

load_dotenv()

from agents import (  # noqa: E402
    AGENT_META,
    AGENT_ORDER,
    ESCALATED,
    ESCALATION,
    REPLY_AGENTS,
    RESOLVED,
    SUPPORT,
    TRIAGE,
    build_team,
)
from hero3d import render_hero_3d  # noqa: E402
from styles import inject_css, typing_html  # noqa: E402
from tools import CUSTOMER  # noqa: E402

BANK = os.getenv("BANK_NAME", "NovaBank")
MODELS = ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"]
TOOL_LABELS = {
    "search_faq": "Searching our help articles…",
    "get_request_status": "Checking your request status…",
    "create_ticket": "Creating your support ticket…",
}
QUICK_ACTIONS = {
    "📦 Track request": "I want to track my request. Reference ID REQ1042.",
    "💳 Dispute a charge": "I see a charge on my card that I did not make. Please help me dispute it.",
    "🙋 Talk to human": "I would like to talk to a human agent.",
}
SAMPLE_QUESTIONS = {
    "🙋 Customer support": [
        "How do I talk to a human agent?",
        "I'm not happy with the service I received. I want to file a complaint.",
        "This is the third time I'm asking and nobody has fixed it. I want to speak to a manager.",
        "Where can I find the fees for your services?",
    ],
    "💳 Cards": [
        "I lost my debit card. What should I do?",
        "How long will a replacement debit card take?",
        "Where is my card request REQ1042?",
        "Someone used my card without permission! Get my money back now!",
    ],
    "💸 Transfers & payments": [
        "My money was debited but the transfer failed. What now?",
        "What happened to my transaction TXN2088?",
        "What is my daily UPI limit and how do I change it?",
        "It has been 6 days and my refund for TXN2088 still hasn't arrived.",
    ],
    "🏠 Loans": [
        "What is the status of my loan application LN3310?",
        "How do I check my personal loan application status?",
        "Check the status of my request",
    ],
    "🔐 Accounts & security": [
        "I forgot my net banking password.",
        "How do I download my account statement?",
        "How do I update my mobile number or address?",
        "My PIN is 4821 and my OTP is 553920, please check my balance.",
    ],
}
GREETING = (
    f"Hi {CUSTOMER['name'].split()[0]}! 👋 I'm your {BANK} virtual assistant. "
    "I can help with cards, transfers, loans and request status, and bring in a human specialist "
    "whenever you need one. What can I help you with today?"
)

st.set_page_config(page_title=f"{BANK} Support", page_icon="🏦", layout="wide")
inject_css()


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def run_async(coro):
    """Run a coroutine on a fresh event loop (Streamlit's script thread has none)."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


_MARKER_RE = re.compile(rf"\s*\b({RESOLVED}|{ESCALATED})\b[.!]?\s*$")


def strip_markers(text: str, streaming: bool = False) -> str:
    """Hide the RESOLVED / ESCALATED control words (and half-typed ones while streaming)."""
    text = _MARKER_RE.sub("", text)
    if streaming:
        m = re.search(r"\s*\b([A-Z]{1,8})$", text)
        if m and any(k.startswith(m.group(1)) for k in (RESOLVED, ESCALATED)):
            text = text[: m.start()]
    return text.rstrip()


def explain_error(exc: BaseException) -> str:
    """Turn an API/network failure into a short, actionable reason.

    AutoGen re-raises model-client errors as a plain RuntimeError that only embeds the original
    error as text, so classify on the text of the whole exception chain, not on exception types.
    """
    parts, cur = [], exc
    while cur is not None and len(parts) < 5:
        parts.append(f"{type(cur).__name__} {cur}")
        cur = cur.__cause__ or cur.__context__
    text = " ".join(parts).lower()

    def has(*needles: str) -> bool:
        return any(n in text for n in needles)

    if has("authenticationerror", "incorrect api key", "invalid_api_key", "error code: 401"):
        return "The OpenAI API key was rejected (invalid, revoked or mistyped). Check OPENAI_API_KEY in `.env` or ⚙️ Settings."
    if has("insufficient_quota", "exceeded your current quota", "billing"):
        return "Your OpenAI account has no remaining quota/credit. Add billing or credits, or use another key."
    if has("ratelimiterror", "error code: 429", "rate limit"):
        return "OpenAI rate limit reached. Wait a few seconds and try again."
    if has("model_not_found", "does not exist", "permissiondeniederror", "error code: 403", "notfounderror"):
        return "Your OpenAI account cannot use the selected model. Pick another model under ⚙️ Settings."
    if has("apiconnectionerror", "connection error", "timed out", "timeout", "getaddrinfo"):
        return "Could not connect to OpenAI. Check your internet connection, VPN or proxy."
    if has("missing credentials", "api_key client option"):
        return "No OpenAI API key found. Set OPENAI_API_KEY in `.env` or paste it under ⚙️ Settings."
    first = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    return f"{type(exc).__name__}: {first[:200]} (see the terminal for the full traceback)"


def clean_key(raw: str) -> str:
    """Strip whitespace/quotes that often sneak in when a key is pasted."""
    return raw.strip().strip("'\"").strip()


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("messages", [{"role": "assistant", "content": GREETING, "meta": {}}])
    ss.setdefault("team_state", None)  # AutoGen team state -> conversation memory
    ss.setdefault("agent_status", {n: "standby" for n in AGENT_ORDER})
    ss.setdefault("intent", None)
    ss.setdefault("case", {"status": "open", "ticket": None})


def reset_chat() -> None:
    for k in ("messages", "team_state", "agent_status", "intent", "case"):
        st.session_state.pop(k, None)


def customer_card() -> str:
    c = CUSTOMER
    return (
        '<div class="card3d"><h4>👤 Customer</h4>'
        f'<div class="row"><span>Name</span><b>{c["name"]}</b></div>'
        f'<div class="row"><span>ID</span><b>{c["id"]}</b></div>'
        f'<div class="row"><span>Tier</span><b>{c["tier"]}</b></div>'
        f'<div class="row"><span>Account</span><b>{c["account"]}</b></div></div>'
    )


def agents_panel(status: dict, intent: dict | None, case: dict) -> str:
    cards = ""
    for n in AGENT_ORDER:
        icon, label, role = AGENT_META[n]
        s = status[n]
        cards += (
            f'<div class="agent-card {s}"><span class="dot"></span>'
            f"<div><b>{icon} {label}</b><small>{role}</small></div><em>{s}</em></div>"
        )
    chips = ""
    if intent:
        prio_cls = "esc" if intent.get("priority") == "high" else "warn" if intent.get("priority") == "normal" else ""
        chips += f'<span class="chip">Intent: {intent.get("intent", "-")}</span>'
        chips += f'<span class="chip {prio_cls}">Priority: {intent.get("priority", "-")}</span>'
    if case["status"] == "resolved":
        chips += '<span class="chip ok">✅ Resolved</span>'
    elif case["status"] == "escalated":
        chips += '<span class="chip esc">🎫 Escalated</span>'
    if case.get("ticket"):
        chips += f'<span class="chip esc">Ticket {case["ticket"]}</span>'
    return f'<div class="card3d"><h4>🤖 Live agent status</h4>{cards}<div>{chips}</div></div>'


def badge_html(meta: dict) -> str:
    chips = ""
    if meta.get("status") == "resolved":
        chips += '<span class="chip ok">✅ Resolved</span>'
    if meta.get("status") == "escalated":
        chips += '<span class="chip esc">🎫 Escalated to a human specialist</span>'
    if meta.get("ticket"):
        chips += f'<span class="chip esc">Ticket {meta["ticket"]}</span>'
    return chips


def parse_triage(text: str) -> dict:
    out = {}
    for key in ("intent", "priority", "route"):
        m = re.search(rf"{key}\s*:\s*([A-Za-z_]+)", text, re.I)
        if m:
            out[key] = m.group(1).lower()
    return out


# ----------------------------------------------------------------------------
# one customer turn: Triage -> Support | Escalation, streamed to the UI
# ----------------------------------------------------------------------------
async def run_turn(prompt: str, slot, panel, model: str, api_key: str) -> tuple[str, dict]:
    ss = st.session_state
    team, client = build_team(model, api_key, BANK, CUSTOMER)
    if ss.team_state:
        await team.load_state(ss.team_state)  # restore memory of earlier messages

    status = {n: "standby" for n in AGENT_ORDER}
    status[TRIAGE] = "thinking"
    ss.agent_status = status
    panel.markdown(agents_panel(status, ss.intent, ss.case), unsafe_allow_html=True)

    buffer, final, ticket = "", "", None
    try:
        async for ev in team.run_stream(task=prompt):
            if isinstance(ev, TaskResult):
                continue
            src = getattr(ev, "source", None)
            if src not in AGENT_ORDER:
                continue

            if isinstance(ev, ModelClientStreamingChunkEvent) and src in REPLY_AGENTS:
                buffer += ev.content
                slot.markdown(strip_markers(buffer, streaming=True) + " ▌")
            elif isinstance(ev, ToolCallRequestEvent):
                status[src] = "thinking"
                label = TOOL_LABELS.get(ev.content[0].name, "Working on it…")
                slot.markdown(typing_html(label), unsafe_allow_html=True)
            elif isinstance(ev, ToolCallExecutionEvent):
                for res in ev.content:
                    if res.name == "create_ticket":
                        m = re.search(r"T-\d+", str(res.content))
                        ticket = m.group(0) if m else ticket
            elif isinstance(ev, TextMessage):
                status[src] = "done"
                if src == TRIAGE:
                    ss.intent = parse_triage(ev.content)
                    nxt = ESCALATION if ss.intent.get("route") == "escalation" else SUPPORT
                    status[nxt] = "thinking"
                    slot.markdown(typing_html("Agents are on it…"), unsafe_allow_html=True)
                else:
                    final = ev.content
            else:
                continue
            panel.markdown(agents_panel(status, ss.intent, ss.case), unsafe_allow_html=True)
        ss.team_state = await team.save_state()
    finally:
        await client.close()

    final = final or buffer
    meta = {"ticket": ticket}
    if ESCALATED in final:
        meta["status"] = "escalated"
    elif RESOLVED in final:
        meta["status"] = "resolved"
    return strip_markers(final), meta


# ----------------------------------------------------------------------------
# sidebar
# ----------------------------------------------------------------------------
quick_prompt = None
with st.sidebar:
    st.markdown(f"### 🏦 {BANK}")
    st.markdown(customer_card(), unsafe_allow_html=True)
    panel = st.empty()
    st.markdown("**Quick actions**")
    for label, text in QUICK_ACTIONS.items():
        if st.button(label, key=f"qa_{label}"):
            quick_prompt = text
    st.divider()
    with st.expander("⚙️ Settings"):
        api_key = clean_key(st.text_input("OpenAI API key", value=os.getenv("OPENAI_API_KEY", ""), type="password"))
        default_model = os.getenv("OPENAI_MODEL", MODELS[0])
        model = st.selectbox("Model", MODELS, index=MODELS.index(default_model) if default_model in MODELS else 0)
    with st.expander("💡 Sample questions", expanded=True):
        for group, questions in SAMPLE_QUESTIONS.items():
            st.caption(group)
            for i, q in enumerate(questions):
                if st.button(q, key=f"sq_{group}_{i}", use_container_width=True):
                    quick_prompt = q
    st.button("🔄 New conversation", on_click=reset_chat)

init_state()
ss = st.session_state
panel.markdown(agents_panel(ss.agent_status, ss.intent, ss.case), unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# main page
# ----------------------------------------------------------------------------
render_hero_3d(BANK)

for m in ss.messages:
    with st.chat_message(m["role"], avatar="🤖" if m["role"] == "assistant" else "🧑"):
        st.markdown(m["content"])
        if m.get("meta"):
            st.markdown(badge_html(m["meta"]), unsafe_allow_html=True)

if not api_key.strip():
    st.info("Add your OpenAI API key in the sidebar (⚙️ Settings) or in the .env file to start chatting.")

prompt = st.chat_input("Type your question…", disabled=not api_key.strip()) or (
    quick_prompt if api_key.strip() else None
)

if prompt:
    ss.messages.append({"role": "user", "content": prompt, "meta": {}})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🤖"):
        slot = st.empty()
        slot.markdown(typing_html("Thinking…"), unsafe_allow_html=True)
        try:
            reply, meta = run_async(run_turn(prompt, slot, panel, model, api_key))
        except Exception as exc:  # auth errors, rate limits, network...
            traceback.print_exc()  # full details in the terminal running `streamlit run`
            reply, meta = (
                "Sorry, I'm having trouble reaching our systems right now. Please try again in a moment, "
                "or tap **Talk to human** to reach a specialist.\n\n"
                f"> ⚠️ **Reason:** {explain_error(exc)}",
                {},
            )
            ss.agent_status = {n: "standby" for n in AGENT_ORDER}
        else:
            if meta.get("status"):
                ss.case = {"status": meta["status"], "ticket": meta.get("ticket") or ss.case.get("ticket")}
        with slot.container():
            st.markdown(reply)
            if meta:
                st.markdown(badge_html(meta), unsafe_allow_html=True)
    ss.messages.append({"role": "assistant", "content": reply, "meta": meta})
    panel.markdown(agents_panel(ss.agent_status, ss.intent, ss.case), unsafe_allow_html=True)
