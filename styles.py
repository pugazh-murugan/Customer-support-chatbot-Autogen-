"""3D-style CSS for the Streamlit app (glassmorphism, depth, tilt, raised buttons)."""
import streamlit as st

CSS = """
<style>
/* ---------- page background: deep gradient with glowing orbs ---------- */
.stApp {
  background:
    radial-gradient(900px 500px at 12% -10%, rgba(124,92,255,.28), transparent 60%),
    radial-gradient(800px 500px at 95% 5%, rgba(0,229,255,.18), transparent 60%),
    radial-gradient(900px 600px at 50% 120%, rgba(255,92,170,.14), transparent 60%),
    linear-gradient(160deg, #080c1a 0%, #0d1330 55%, #0a0f24 100%);
  background-attachment: fixed;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.2rem; max-width: 980px; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(18,25,54,.92), rgba(10,15,36,.95));
  border-right: 1px solid rgba(255,255,255,.08);
  box-shadow: 8px 0 40px rgba(0,0,0,.45);
}

/* ---------- reusable 3D glass card with hover tilt ---------- */
.card3d {
  background: linear-gradient(145deg, rgba(255,255,255,.09), rgba(255,255,255,.03));
  border: 1px solid rgba(255,255,255,.12);
  border-radius: 18px;
  padding: 14px 16px;
  margin-bottom: 14px;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  box-shadow: 0 12px 30px rgba(0,0,0,.45), 0 2px 0 rgba(255,255,255,.08) inset, 0 -4px 12px rgba(0,0,0,.25) inset;
  transform: perspective(900px) rotateX(0deg) rotateY(0deg);
  transition: transform .35s ease, box-shadow .35s ease;
}
.card3d:hover {
  transform: perspective(900px) rotateX(3deg) rotateY(-4deg) translateZ(8px);
  box-shadow: 0 22px 44px rgba(0,0,0,.55), 0 0 28px rgba(124,92,255,.25);
}
.card3d h4 { margin: 0 0 6px 0; font-size: .95rem; letter-spacing: .4px; color: #fff; }
.card3d .row { display:flex; justify-content:space-between; font-size:.82rem; color:#b9c2ee; margin:3px 0; }
.card3d .row b { color:#fff; font-weight:600; }

/* ---------- agent status panel ---------- */
.agent-card {
  display:flex; align-items:center; gap:10px; padding:9px 10px; margin:6px 0; border-radius:12px;
  background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.07);
  transform: translateZ(0); transition: transform .25s, background .25s;
}
.agent-card:hover { transform: translateX(4px) translateY(-2px); background: rgba(255,255,255,.08); }
.agent-card div { flex:1; line-height:1.15; }
.agent-card b { font-size:.85rem; color:#fff; }
.agent-card small { display:block; font-size:.7rem; color:#8f9ad6; }
.agent-card em { font-style:normal; font-size:.66rem; text-transform:uppercase; letter-spacing:.8px; color:#8f9ad6; }
.agent-card .dot { width:10px; height:10px; border-radius:50%; background:#4a527f; box-shadow:0 0 0 0 transparent; }
.agent-card.thinking .dot { background:#ffc857; animation:pulse 1.1s infinite; }
.agent-card.thinking em { color:#ffc857; }
.agent-card.done .dot { background:#38e6a3; box-shadow:0 0 10px #38e6a3; }
.agent-card.done em { color:#38e6a3; }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(255,200,87,.7)} 70%{box-shadow:0 0 0 9px rgba(255,200,87,0)} 100%{box-shadow:0 0 0 0 rgba(255,200,87,0)} }

.chip { display:inline-block; padding:3px 10px; border-radius:999px; font-size:.72rem; font-weight:600; margin:4px 6px 0 0;
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14); color:#dfe5ff; }
.chip.ok { background:rgba(56,230,163,.14); border-color:rgba(56,230,163,.5); color:#7dffd0; }
.chip.esc { background:rgba(255,92,170,.14); border-color:rgba(255,92,170,.5); color:#ff9ccd; }
.chip.warn { background:rgba(255,200,87,.14); border-color:rgba(255,200,87,.5); color:#ffd98a; }

/* ---------- chat bubbles ---------- */
[data-testid="stChatMessage"] {
  border-radius: 20px; padding: 14px 18px; margin: 12px 0;
  transform: perspective(1000px) rotateX(0deg);
  transition: transform .3s ease, box-shadow .3s ease;
}
[data-testid="stChatMessage"]:hover { transform: perspective(1000px) rotateX(2deg) rotateY(-1.5deg) translateY(-3px); }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color:#eef1ff; line-height:1.55; }

/* bot = glowing glass */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]),
[data-testid="stChatMessage"]:has([aria-label^="Chat message from assistant"]) {
  background: linear-gradient(145deg, rgba(255,255,255,.10), rgba(255,255,255,.03));
  border: 1px solid rgba(0,229,255,.25);
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  box-shadow: 0 10px 34px rgba(0,229,255,.12), 0 1px 0 rgba(255,255,255,.18) inset, 0 -6px 14px rgba(0,0,0,.25) inset;
}
/* user = raised 3D button */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([aria-label^="Chat message from user"]) {
  background: linear-gradient(160deg, #8d6bff 0%, #5a3fe0 100%);
  border: 1px solid rgba(255,255,255,.28);
  box-shadow: 0 7px 0 #3a26a8, 0 16px 26px rgba(0,0,0,.5), 0 2px 0 rgba(255,255,255,.35) inset;
  width: 86%; margin-left: auto;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p,
[data-testid="stChatMessage"]:has([aria-label^="Chat message from user"]) p { color:#fff; }

/* ---------- typing indicator ---------- */
.typing { display:inline-flex; gap:6px; align-items:center; padding:4px 2px; }
.typing span { width:9px; height:9px; border-radius:50%; background:linear-gradient(145deg,#9b6bff,#00e5ff);
  box-shadow:0 3px 8px rgba(0,229,255,.5); animation:bounce 1.2s infinite ease-in-out; }
.typing span:nth-child(2){ animation-delay:.15s } .typing span:nth-child(3){ animation-delay:.3s }
.typing-label { color:#9fb0ff; font-size:.8rem; margin-left:6px; }
@keyframes bounce { 0%,80%,100%{ transform:translateY(0) scale(.85); opacity:.6 } 40%{ transform:translateY(-9px) scale(1.1); opacity:1 } }

/* ---------- buttons: raised 3D keys ---------- */
.stButton > button {
  width:100%; border-radius:14px; border:1px solid rgba(255,255,255,.22); color:#fff; font-weight:600;
  background: linear-gradient(160deg, #3f4bd8 0%, #6f45e8 100%);
  box-shadow: 0 5px 0 #2a2f98, 0 10px 18px rgba(0,0,0,.45), 0 1px 0 rgba(255,255,255,.3) inset;
  transition: transform .12s ease, box-shadow .12s ease, filter .2s;
}
.stButton > button:hover { filter: brightness(1.12); transform: translateY(-2px); border-color:#fff; color:#fff; }
.stButton > button:active { transform: translateY(4px); box-shadow: 0 1px 0 #2a2f98, 0 4px 8px rgba(0,0,0,.4); }

/* ---------- readable text even without .streamlit/config.toml ---------- */
.stApp [data-testid="stMarkdownContainer"], .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp .stCaption { color:#e8ecff; }

/* ---------- chat input ---------- */
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea { background: rgba(18,25,54,.92) !important; color:#fff !important; }
[data-testid="stChatInput"] textarea::placeholder { color:#8f9ad6 !important; }
[data-testid="stChatInput"] { border-radius: 18px; box-shadow: 0 10px 30px rgba(0,0,0,.5), 0 0 0 1px rgba(124,92,255,.4); }
[data-testid="stBottom"] > div { background: transparent; }
hr { border-color: rgba(255,255,255,.1); }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def typing_html(label: str = "") -> str:
    lab = f'<span class="typing-label">{label}</span>' if label else ""
    return f'<div class="typing"><span></span><span></span><span></span>{lab}</div>'
