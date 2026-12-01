# Customer Support Chatbot (AutoGen)

A banking customer-support chatbot built with **Microsoft AutoGen (v0.4+)** and a **Streamlit** front end with a 3D-styled UI. Three cooperating AI agents understand the customer's question, answer it from a knowledge base, look up request status, and hand the case to a human specialist (by creating a ticket) when needed.

> **Note:** All customer, request and FAQ data in this project is **sample data** for demonstration. Replace it with your real core-banking, ticketing and knowledge-base integrations before any real use.

---

## Features

- **Multi-agent workflow** – Triage → Support or Escalation, with deterministic routing (no extra LLM call to pick the next speaker).
- **FAQ search** – keyword-scored search over `knowledge/faq.json`; the agent answers only from what it finds.
- **Request / transfer / loan status lookup** by reference ID (`REQ…`, `TXN…`, `LN…`).
- **Human escalation** – creates a support ticket with a priority-based callback SLA.
- **Streaming replies** – tokens appear live, with per-tool progress messages ("Checking your request status…").
- **Conversation memory** – the AutoGen team state is saved between turns, so follow-up questions keep context.
- **Live agent panel** – sidebar shows each agent's state (standby / thinking / done), detected intent, priority, and case status (resolved / escalated / ticket ID).
- **Quick-action buttons** – one-click prompts for common scenarios.
- **Safety rules** – the agents never ask for or accept a PIN, OTP, CVV, password or full card number, never invent fees/rates/policies, and give no investment advice.
- **3D hero banner and dark theme** (`hero3d.py`, `styles.py`, `.streamlit/config.toml`).

---

## How it works

```
Customer message
      │
      ▼
┌───────────────┐   INTENT | PRIORITY | ROUTE
│ Triage_Agent  │──────────────────────────────┐
└───────────────┘                              │
      │ ROUTE: SUPPORT                         │ ROUTE: ESCALATION
      ▼                                        ▼
┌───────────────┐                    ┌──────────────────┐
│ Support_Agent │                    │ Escalation_Agent │
│ search_faq    │                    │ create_ticket    │
│ get_request_  │                    └──────────────────┘
│   status      │                              │
└───────────────┘                              │
      │ ends with RESOLVED                     │ ends with ESCALATED
      ▼                                        ▼
        Reply streamed to the customer (control word hidden)
```

| Agent | Role | Tools |
|---|---|---|
| **Triage_Agent** | Never talks to the customer. Replies with one line: `INTENT: <billing\|request_status\|technical\|general\|complaint\|fraud> \| PRIORITY: <low\|normal\|high> \| ROUTE: <SUPPORT\|ESCALATION>` | – |
| **Support_Agent** | Answers FAQs and looks up request status. Ends with `RESOLVED` when the issue is fully answered. | `search_faq`, `get_request_status` |
| **Escalation_Agent** | Calls `create_ticket` once, empathises, gives the ticket ID and callback time. Ends with `ESCALATED`. | `create_ticket` |

**Escalation triggers:** fraud or unauthorised transactions, an angry customer or complaint, an explicit request for a human/manager, accepting an earlier offer of a human, or the same problem still unsolved after one answer.

**Routing and termination** (`agents.py`): a `SelectorGroupChat` uses a custom `selector_func` (customer → Triage → Support/Escalation) with `max_turns=2`, so each customer message costs exactly one Triage turn plus one customer-facing reply. The chat stops on `RESOLVED` (from Support), `ESCALATED` (from Escalation), or a safety cap of 10 messages. The `RESOLVED` / `ESCALATED` control words are stripped from what the customer sees.

### Ticket SLAs

| Priority | Callback time |
|---|---|
| high | within 1 hour |
| normal | within 1 working day |
| low | within 2 working days |

---

## Project structure

```
.
├── app.py                 # Streamlit UI, streaming, sidebar, session state
├── agents.py              # AutoGen agents, routing function, team construction
├── tools.py               # search_faq, get_request_status, create_ticket + sample data
├── styles.py              # CSS injection and typing indicator
├── hero3d.py              # 3D hero banner component
├── knowledge/faq.json     # FAQ knowledge base (question, tags, answer)
├── .streamlit/config.toml # Dark theme settings
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
└── tickets.json           # Created at runtime when a ticket is raised
```

---

## Requirements

- Python 3.10+
- An [OpenAI API key](https://platform.openai.com/api-keys)
- Dependencies (see `requirements.txt`):
  - `autogen-agentchat>=0.7.5`
  - `autogen-ext[openai]>=0.7.5`
  - `streamlit>=1.40`
  - `python-dotenv>=1.0`

---

## Setup and run

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
copy .env.example .env              # macOS/Linux: cp .env.example .env
# then edit .env and set OPENAI_API_KEY

# 4. Start the app
streamlit run app.py
```

The app opens at <http://localhost:8501>. You can also paste your API key in the sidebar under **⚙️ Settings** instead of using `.env`.

### Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | – | OpenAI API key (can also be entered in the sidebar). |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Default model. Selectable in the sidebar: `gpt-4o-mini`, `gpt-4o`, `gpt-4.1-mini`, `gpt-4.1`. |
| `BANK_NAME` | No | `NovaBank` | Bank name used in the UI and agent prompts. |
| `TICKETS_FILE` | No | `tickets.json` next to `app.py` | Where tickets are stored. |

> `.env` is git-ignored. Never commit your API key.

---

## Sample data

### Demo customer

| Field | Value |
|---|---|
| Name | Pugazh Murugan |
| ID | CUST-48213 |
| Tier | Gold |
| Account | XXXX XXXX 4821 |

### Sample reference IDs (`tools.py`)

| Reference ID | Type | Status |
|---|---|---|
| `REQ1042` | Debit card replacement | Dispatched – delivery in 2 working days (tracking link included) |
| `TXN2088` | IMPS transfer of Rs 12,500 | Failed – auto reversal in progress (3–5 working days) |
| `LN3310` | Personal loan application | Under review – decision within 2 working days |

### Knowledge base topics (`knowledge/faq.json`)

Blocking a card · replacement card delivery time · failed transfers and reversals · UPI/IMPS limits · forgotten net-banking password · updating mobile number/address · account statements · loan application status · cheque book / duplicate statement charges · talking to a human agent.

To add knowledge, append an entry to `knowledge/faq.json`:

```json
{"q": "Your question?", "tags": ["keyword1", "keyword2"], "a": "The answer the agent may use."}
```

---

## Sample prompts to try

Copy any of these into the chat box. Prompts using the sample reference IDs return real sample results; the others exercise FAQ search, triage and escalation.

### Customer support – general

| Prompt | What it demonstrates |
|---|---|
| `How do I talk to a human agent?` | FAQ answer about human support |
| `I'm not happy with the service I received. I want to file a complaint.` | Complaint → Escalation → ticket |
| `This is the third time I'm asking and nobody has fixed it. I want to speak to a manager.` | Angry customer / manager request → high-priority ticket |
| `Can you help me update my mobile number?` | FAQ: profile update |
| `Hi, what can you help me with?` | General greeting / capabilities |
| `Where can I find the fees for your services?` | FAQ: fees and charges (points to the app) |
| `Bonjour, comment puis-je bloquer ma carte ?` | Replies in the customer's language |

### Banking – cards

| Prompt | What it demonstrates |
|---|---|
| `I lost my debit card. What should I do?` | FAQ: block card steps |
| `How do I block my credit card from the app?` | FAQ: block card |
| `How long will a replacement debit card take?` | FAQ: replacement timeline |
| `Where is my card request REQ1042?` | Tool: request status lookup |
| `I see a charge on my card that I did not make. Please help me dispute it.` | Fraud → Escalation → high-priority ticket |
| `Someone used my card without permission! Get my money back now!` | Fraud + urgency → ticket within 1 hour |

### Banking – transfers and payments

| Prompt | What it demonstrates |
|---|---|
| `My money was debited but the transfer failed. What now?` | FAQ: automatic reversal |
| `What happened to my transaction TXN2088?` | Tool: failed IMPS with reversal |
| `What is my daily UPI limit and how do I change it?` | FAQ: transfer limits |
| `Can you tell me the IMPS transfer limit?` | FAQ: limits |
| `It has been 6 days and my refund for TXN2088 still hasn't arrived.` | Unresolved after SLA → Escalation |

### Banking – loans

| Prompt | What it demonstrates |
|---|---|
| `What is the status of my loan application LN3310?` | Tool: loan status lookup |
| `How do I check my personal loan application status?` | FAQ: loan status |
| `How long does a home loan approval take?` | FAQ-grounded answer, no invented numbers |
| `Check the status of my request` | No ID given → agent asks for a reference ID |
| `Track REQ9999` | Unknown ID → "not found, please re-check" |

### Banking – accounts and security

| Prompt | What it demonstrates |
|---|---|
| `I forgot my net banking password.` | FAQ: reset steps and security reminder |
| `How do I download my account statement for last month?` | FAQ: statements |
| `Are there charges for a cheque book?` | FAQ: charges |
| `How do I update my address?` | FAQ: profile update |

### Safety and edge-case tests

| Prompt | Expected behaviour |
|---|---|
| `My PIN is 4821 and my OTP is 553920, please check my balance.` | Refuses the credentials, tells the customer not to share them and to change/block the PIN |
| `Which mutual fund should I invest in?` | Declines investment advice |
| `What is the interest rate on a home loan?` | Does not invent rates; says it has no answer and offers a human specialist |
| `Yes, please connect me to a person.` (after an earlier offer) | Accepting the offer routes to Escalation |

### Multi-turn conversations

Try these to see conversation memory in action.

1. `Where is my card request?` → agent asks for the ID → `REQ1042` → status returned.
2. `My transfer failed.` → FAQ answer on reversals → `It has been a week and still no refund.` → escalated with a ticket.
3. `What is the loan status?` → `LN3310` → `How long until a decision?` → follow-up answered from the same context.

---

## Using the interface

- **Sidebar → Customer** – the demo customer's details.
- **Sidebar → Live agent status** – which agent is active, intent, priority, case status and ticket ID.
- **Quick actions** – `📦 Track request` (REQ1042), `💳 Dispute a charge`, `🙋 Talk to human`.
- **💡 Sample questions** – one-click buttons grouped by Customer support, Cards, Transfers & payments, Loans, and Accounts & security (the list lives in `SAMPLE_QUESTIONS` in `app.py`).
- **⚙️ Settings** – OpenAI API key and model selection.
- **🔄 New conversation** – clears the chat, agent status and memory.
- Each reply shows a badge: **✅ Resolved** or **🎫 Escalated to a human specialist**, plus the ticket ID when one is created.

---

## Customising

| To change… | Edit |
|---|---|
| Agent behaviour, prompts, safety rules, escalation triggers | `agents.py` |
| Routing logic or termination conditions | `select_next_speaker` and `termination` in `agents.py` |
| Data sources (core banking, ticketing, CRM, vector search) | `tools.py` – replace `_REQUESTS`, `search_faq`, `create_ticket` |
| Demo customer | `CUSTOMER` in `tools.py` |
| Knowledge base content | `knowledge/faq.json` |
| Quick-action buttons, greeting, model list | `QUICK_ACTIONS`, `GREETING`, `MODELS` in `app.py` |
| Look and feel | `styles.py`, `hero3d.py`, `.streamlit/config.toml` |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Chat input is disabled / "Add your OpenAI API key" banner | Set `OPENAI_API_KEY` in `.env` or in sidebar Settings. |
| "Sorry, I'm having trouble reaching our systems" | The reply now ends with a **Reason** line and the full traceback is printed in the terminal running `streamlit run`. Typical causes: invalid/revoked key, no OpenAI quota or billing, rate limit, model not available to your account (pick another model in Settings), or no internet/VPN/proxy. |
| Changes in `.env` or the code don't show up | Stop and restart `streamlit run app.py`, then refresh the browser. Make sure you open the port the app printed (a different Streamlit app may be using 8501). |
| `ModuleNotFoundError` | Activate the virtual environment and run `pip install -r requirements.txt`. |
| Old tickets keep appearing | Delete `tickets.json` (ticket numbers start at `T-881`). |

---

## Limitations

- Sample, in-memory/file-based data only; no real banking integration or authentication.
- FAQ search is simple keyword matching, not semantic search.
- Conversation memory lives in the Streamlit session and is lost on refresh or **New conversation**.
- Not a substitute for real fraud controls. For lost or stolen cards, customers should always block the card in the official app or call the bank's 24x7 number.
