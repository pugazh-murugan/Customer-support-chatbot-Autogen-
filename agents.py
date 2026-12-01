"""AutoGen (v0.4+) agents and team for the customer support bot."""
from __future__ import annotations

from typing import Sequence

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.messages import BaseAgentEvent, BaseChatMessage
from autogen_agentchat.teams import SelectorGroupChat
from autogen_core.models import ChatCompletionClient
from autogen_ext.models.openai import OpenAIChatCompletionClient

from tools import create_ticket, get_request_status, search_faq

TRIAGE = "Triage_Agent"
SUPPORT = "Support_Agent"
ESCALATION = "Escalation_Agent"
AGENT_ORDER = [TRIAGE, SUPPORT, ESCALATION]
AGENT_META = {
    TRIAGE: ("🧭", "Triage Agent", "Understands & routes"),
    SUPPORT: ("💬", "Support Agent", "FAQs & request status"),
    ESCALATION: ("🎫", "Escalation Agent", "Human hand-off"),
}
REPLY_AGENTS = (SUPPORT, ESCALATION)  # the agents that talk to the customer

RESOLVED = "RESOLVED"
ESCALATED = "ESCALATED"
MAX_MESSAGES = 10  # safety net per customer message (a normal turn uses 3)


def make_model_client(model: str, api_key: str) -> ChatCompletionClient:
    return OpenAIChatCompletionClient(model=model, api_key=api_key)


def select_next_speaker(messages: Sequence[BaseAgentEvent | BaseChatMessage]) -> str:
    """Deterministic routing: customer -> Triage -> (Support | Escalation).

    The team is stateful across customer messages, so scan the thread backwards and
    react to the most recent relevant message only.
    """
    for msg in reversed(messages):
        if msg.source == "user":
            return TRIAGE
        if msg.source == TRIAGE:
            text = str(getattr(msg, "content", "")).upper()
            return ESCALATION if "ROUTE: ESCALATION" in text else SUPPORT
        if msg.source in REPLY_AGENTS:
            return TRIAGE
    return TRIAGE


def build_team(model: str, api_key: str, bank: str, customer: dict) -> tuple[SelectorGroupChat, ChatCompletionClient]:
    client = make_model_client(model, api_key)
    who = f"Customer: {customer['name']} (ID {customer['id']}, {customer['tier']} tier)."

    safety = (
        "SECURITY RULES (always): never ask for or accept a PIN, OTP, CVV, password or full card "
        "number. If the customer shares one, tell them not to share it and to change/block it. "
        "Never invent policies, fees, rates or statuses - use your tools. Give no investment advice."
    )

    triage = AssistantAgent(
        TRIAGE,
        model_client=client,
        description="Classifies the customer's intent and picks who answers.",
        system_message=(
            f"You are the triage agent for {bank}. {who}\n"
            "You never talk to the customer. Read the customer's latest message in the context of the "
            "whole conversation and reply with exactly ONE line:\n"
            "INTENT: <billing|request_status|technical|general|complaint|fraud> | "
            "PRIORITY: <low|normal|high> | ROUTE: <SUPPORT|ESCALATION>\n\n"
            "ROUTE: ESCALATION only when: the customer reports fraud or a transaction they did NOT make, is "
            "angry or making a complaint, explicitly asks for a human/manager, accepts an earlier offer to "
            "talk to a human, the same problem is still unsolved after one answer, or a failed transfer has "
            "still not been reversed after the 5 working days the FAQ promises. Otherwise ROUTE: SUPPORT.\n"
            "These are ordinary how-to / status questions and MUST be ROUTE: SUPPORT (the FAQ answers them): "
            "a transfer/payment that failed or was debited but not completed (automatic reversal in 3-5 "
            "working days), a lost or stolen card (how to block it), a replacement card, limits, statements, "
            "password reset, fees, loan status, or any reference ID lookup. Do NOT escalate just because "
            "money is involved or the customer sounds worried; escalate only if the rules above match.\n"
            "PRIORITY high = confirmed fraud/unauthorised transactions or an angry customer; lost/stolen card "
            "= normal unless fraud is mentioned.\n\n"
            "Examples:\n"
            "Customer: My money was debited but the transfer failed. What now?\n"
            "-> INTENT: billing | PRIORITY: normal | ROUTE: SUPPORT\n"
            "Customer: I lost my debit card. What should I do?\n"
            "-> INTENT: general | PRIORITY: normal | ROUTE: SUPPORT\n"
            "Customer: Someone used my card without permission!\n"
            "-> INTENT: fraud | PRIORITY: high | ROUTE: ESCALATION\n"
            "Customer: It has been 6 days and my refund still hasn't arrived.\n"
            "-> INTENT: billing | PRIORITY: high | ROUTE: ESCALATION"
        ),
    )

    support = AssistantAgent(
        SUPPORT,
        model_client=client,
        model_client_stream=True,
        tools=[search_faq, get_request_status],
        reflect_on_tool_use=True,
        description="Answers FAQs and looks up request status.",
        system_message=(
            f"You are the friendly, concise customer support agent for {bank}. {who}\n"
            "The previous line from Triage is an internal routing note - never mention it.\n"
            "- For policy / how-to questions call `search_faq` first and answer ONLY from the result.\n"
            "- When the customer gives a reference ID (REQ..., TXN..., LN...) call `get_request_status`. "
            "If they ask about a status but gave no ID, ask for it.\n"
            "- If the FAQ has no answer, say so honestly and ask if they would like a human specialist.\n"
            "- Keep replies short (2-5 sentences), warm, and in the customer's language.\n"
            f"- When the customer's issue is fully answered, end your message with the word {RESOLVED}. "
            f"If you asked a question or more help is needed, do NOT write {RESOLVED}.\n"
            f"{safety}\n\n"
            "Examples:\n"
            "Customer: Where is my card request REQ1042?\n"
            "-> (calls get_request_status) 'Good news, Pugazh! Your debit card replacement (REQ1042) was "
            f"dispatched yesterday and should arrive within 2 working days. Anything else I can help with? {RESOLVED}'\n"
            "Customer: What is the UPI limit?\n"
            "-> (calls search_faq) 'Your limit depends on your account type and is shown in the app under "
            "Settings > Transaction limits. Would you like to know how to change it?'"
        ),
    )

    escalation = AssistantAgent(
        ESCALATION,
        model_client=client,
        model_client_stream=True,
        tools=[create_ticket],
        reflect_on_tool_use=True,
        description="Creates a ticket and hands the case to a human specialist.",
        system_message=(
            f"You are the escalation agent for {bank}. {who}\n"
            "Always call `create_ticket` exactly once with a short summary of the whole case (no PINs, OTPs "
            "or card numbers) and the right priority ('high' for fraud, missing money or an angry customer).\n"
            "Then reply: empathise sincerely, give the ticket ID and the callback time from the tool result, "
            "and add one practical safety tip when relevant (e.g. block a lost/compromised card in the official "
            f"app). End your message with the word {ESCALATED}. Keep it under 5 sentences.\n"
            f"{safety}\n\n"
            "Example:\n"
            "Customer: Someone used my card without permission! Get my money back NOW!\n"
            "-> (calls create_ticket('Unauthorised card transactions reported; customer wants refund', 'high')) "
            "'I'm so sorry, Pugazh - I've raised priority ticket T-883 and a specialist will call you within "
            f"1 hour. Please also block your card in the app right away. {ESCALATED}'"
        ),
    )

    termination = (
        TextMentionTermination(RESOLVED, sources=[SUPPORT])
        | TextMentionTermination(ESCALATED, sources=[ESCALATION])
        | MaxMessageTermination(MAX_MESSAGES)
    )
    team = SelectorGroupChat(
        [triage, support, escalation],
        model_client=client,  # required by the API; unused because selector_func decides
        termination_condition=termination,
        selector_func=select_next_speaker,
        max_turns=2,  # exactly one Triage turn + one customer-facing reply per customer message
    )
    return team, client
