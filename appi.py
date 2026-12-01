import json
import mimetypes
import os
import re
from datetime import datetime, timedelta
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DATA_FILE = "aura_data.json"
AURA_SYMBOL = "◈"

PROMPT_MODES = {
    "Low": {
        "instruction": "Keep responses concise, direct, and to the point, while always completing your thought and examples cleanly.",
        "max_tokens": 1024,
    },
    "Medium": {
        "instruction": "Provide clear, balanced, well-structured answers with helpful examples where useful.",
        "max_tokens": 2560,
    },
    "High": {
        "instruction": "Provide a comprehensive, high-detail response. Break down reasoning step-by-step, include edge cases, clear headings, and thorough examples.",
        "max_tokens": 8192,
    },
}

PLAN_ORDER = ["Free", "Aura Plus", "Aura Pro"]

PLANS = {
    "Free": {
        "price_inr": 0,
        "badge": "Starter",
        "tagline": "Essential daily chat, voice input, libraries & AuraNEWS.",
        "models": ["gemini-3.5-flash-lite", "gemini-3.8-flash"],
        "news_stories": 20,
        "perks": [
            "Models: Gemini 3.5 Flash-Lite & Gemini 3.8 Flash",
            "Speech-to-Text voice input & Temporary Chats",
            "Access to Math, Code, Literature, GK & Science libraries",
            "AuraNEWS vertical wire (default 20 stories per fetch)",
        ],
    },
    "Aura Plus": {
        "price_inr": 499,
        "badge": "Most Popular",
        "tagline": "Faster research, Plus model access & deeper briefings.",
        "models": ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"],
        "news_stories": 25,
        "perks": [
            "Everything in Free",
            "Unlocks Gemini 4 Hydrogen model",
            "High-volume AuraNEWS vertical wire (default 25 stories per fetch)",
            "Switch freely between Free & Aura Plus anytime",
        ],
    },
    "Aura Pro": {
        "price_inr": 1499,
        "badge": "Power User",
        "tagline": "Exclusive Pro model access, deep news & research workflows.",
        "models": [
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
            "gemini-4-hydrogen",
            "gemini-4-carbon",
        ],
        "news_stories": 30,
        "perks": [
            "Everything in Aura Plus",
            "Unlocks flagship Gemini 4 Carbon model",
            "Massive AuraNEWS vertical wire (default 30 stories per fetch)",
            "Switch freely between Free, Aura Plus & Aura Pro anytime",
        ],
    },
}

UPI_APPS = [
    "PhonePe",
    "Google Pay",
    "Paytm",
    "BHIM",
    "Amazon Pay",
    "CRED",
    "Other UPI App",
]

CARD_TYPES = [
    "HDFC Bank",
    "SBI",
    "ICICI Bank",
    "Axis Bank",
    "Kotak Mahindra Bank",
    "Bank of Baroda",
    "Punjab National Bank (PNB)",
    "Other Card",
]

DEFAULT_DATA = {
    "profile": {
        "name": "Akshaj",
        "role": "Student / Builder",
        "custom_instructions": "Be clear, accurate, and well-structured. Use Markdown and code blocks when helpful.",
    },
    "subscription": {
        "plan": "Free",
        "unlocked_plans": ["Free"],
        "billing_cycle": "Monthly",
        "payment_method": None,
        "payment_detail": None,
        "renewed_on": None,
        "next_billing_date": None,
        "last_payment_ref": None,
    },
    "settings": {
        "model": "gemini-3.5-flash-lite",
        "prompt_mode": "Medium",
        "temperature": 0.7,
        "use_search": False,
    },
    "chats": [],
}

LIBRARIES = {
    "📐 Math": {
        "description": "Step-by-step problem solving, proofs, calculus, algebra, number theory, and series.",
        "system_hint": "Act as a clear, rigorous mathematics tutor. Show step-by-step derivations, check edge cases, and format equations clearly.",
        "starters": [
            "Walk me through solving a definite integral by substitution with an example.",
            "Explain the difference between big-O, Omega, and Theta notation with concrete functions.",
            "Show how to test whether an infinite series converges or diverges using comparison tests.",
        ],
    },
    "💻 Code": {
        "description": "Algorithms, debugging, clean architecture, Python/C++/JS/SQL scripts, and explanations.",
        "system_hint": "Act as a sharp software engineer. Write clean, well-commented code, explain time and space complexity, and highlight edge cases.",
        "starters": [
            "Write a clean Python function to parse and evaluate arithmetic expressions safely.",
            "Help me debug a recursive function that hits maximum recursion depth.",
            "Design a small SQL schema and query for tracking study sessions and scores.",
        ],
    },
    "📖 Literature": {
        "description": "Close reading, themes, character analysis, essays, poetry, and structured writing.",
        "system_hint": "Act as an insightful literary analyst and writer. Support interpretations with textual evidence, examine tone and symbolism, and write vividly.",
        "starters": [
            "Analyze how imagery and contrast shape mood in a short passage or poem.",
            "Help me outline a clear, persuasive essay with a strong thesis and counterargument.",
            "Break down the key literary devices—metaphor, irony, foreshadowing, and motif—with examples.",
        ],
    },
    "🌍 General Knowledge (GK)": {
        "description": "History, geography, science, civics, world milestones, and quick factual breakdowns.",
        "system_hint": "Act as an accurate, well-organized general knowledge guide. Give clear facts, timelines, and concise summaries.",
        "starters": [
            "Give me a structured overview of major turning points in world history.",
            "Explain how ocean currents and latitude shape regional climates.",
            "Quiz me with 5 mixed general knowledge questions across science, geography, and history.",
        ],
    },
    "🔬 Science & AI": {
        "description": "Physics, chemistry, biology, environmental science, and machine learning concepts.",
        "system_hint": "Act as a thorough science and AI educator. Connect intuition with exact principles, units, and real-world applications.",
        "starters": [
            "Explain kinematics and Newton's laws on an inclined plane with a worked numerical.",
            "Compare how different soil amendments or organic acids affect heavy metal uptake.",
            "Explain how attention and token streaming work in modern language models.",
        ],
    },
}

NEWS_BEATS = {
    "🌐 Mega Wire (All Beats)": "broad multi-category news wire covering top India & world headlines, technology & AI, science & space, economy & markets, and sports",
    "🔥 Top Headlines": "top major current news headlines around the world and in India",
    "🤖 Tech & AI": "latest technology, software, semiconductors, and artificial intelligence news",
    "🚀 Science & Space": "latest science, physics, biology, climate, and space exploration news",
    "🇮🇳 India & World": "key national news in India and major international developments",
    "🏏 Sports": "latest cricket, chess, hockey, and major global sports news",
}

STARTER_VERTICAL_STORIES = [
    {"id": 1, "beat": "🇮🇳 India & World", "headline": "Manipur IDPs March in Imphal Seeking Safe Return & Welfare Support", "summary": "Displaced residents hold rallies demanding justice, rehabilitation, and support for students and families.", "why_it_matters": "Highlights ongoing humanitarian and administrative priorities in the Northeast.", "bullets": ["Marchers sought safe return to homes and targeted welfare support.", "Protests followed prolonged displacement and relief concerns."], "source_title": "The Indian Express", "source_uri": "https://indianexpress.com/article/india/today-india-breaking-news-live-updates-29-november-2026-jharkhand-ramgarh-road-accident-pm-modi-ex-gratia-rahul-gandhi-sheikh-hasina-10983026/"},
    {"id": 2, "beat": "🇮🇳 India & World", "headline": "Political Clash Builds Ahead of Special Session on Delimitation", "summary": "Opposition leaders criticize seat expansion proposals while coordinating strategy over delimitation bills.", "why_it_matters": "Delimitation reshapes parliamentary representation and federal balance across states.", "bullets": ["Debate centers on proposed Lok Sabha expansion and constituency mapping.", "Opposition parties held consultations ahead of upcoming legislative moves."], "source_title": "The Indian Express", "source_uri": "https://indianexpress.com/article/india/today-india-breaking-news-live-updates-29-november-2026-jharkhand-ramgarh-road-accident-pm-modi-ex-gratia-rahul-gandhi-sheikh-hasina-10983026/"},
    {"id": 3, "beat": "🇮🇳 India & World", "headline": "Highway Crash in Jharkhand Claims 13 Lives; Condolences & Aid Announced", "summary": "A severe road accident on the Ranchi-Patna highway killed 13 passengers, prompting relief announcements.", "why_it_matters": "Underscores highway safety and emergency response challenges on major corridors.", "bullets": ["13 people died in the Ranchi-Patna highway crash.", "Leadership expressed condolences and announced assistance for affected families."], "source_title": "The Indian Awaaz", "source_uri": "https://theindianawaaz.com/top-headlines-that-matter-today-nov-29-2026/"},
    {"id": 4, "beat": "🔥 Top Headlines", "headline": "East Delhi Residential Building Fire Kills Four; Six Rescued", "summary": "An early-morning fire in an e-rickshaw parking area in Vishwas Nagar claimed four lives while firefighters rescued six.", "why_it_matters": "Raises renewed focus on urban fire safety and EV/e-rickshaw parking rules in mixed-use buildings.", "bullets": ["Four people died and two suffered burn injuries in Vishwas Nagar.", "Fire services rescued six residents trapped on the mezzanine level."], "source_title": "The Indian Express", "source_uri": "https://indianexpress.com/article/india/today-india-breaking-news-live-updates-29-november-2026-jharkhand-ramgarh-road-accident-pm-modi-ex-gratia-rahul-gandhi-sheikh-hasina-10983026/"},
    {"id": 5, "beat": "🔥 Top Headlines", "headline": "Strongest Earthquake in 12 Years Hits Los Angeles; LAX Orders Go-Arounds", "summary": "Southern California experienced its strongest tremor in 12 years, prompting temporary flight go-arounds at LAX.", "why_it_matters": "Demonstrates rapid seismic response across major aviation and urban hubs.", "bullets": ["Air traffic control directed incoming flights to perform go-arounds at LAX.", "Shaking was felt across the Los Angeles metropolitan area."], "source_title": "The Indian Express", "source_uri": "https://indianexpress.com/article/india/today-india-breaking-news-live-updates-29-november-2026-jharkhand-ramgarh-road-accident-pm-modi-ex-gratia-rahul-gandhi-sheikh-hasina-10983026/"},
    {"id": 6, "beat": "🤖 Tech & AI", "headline": "DeepMind Leadership Highlights Self-Improvement Behind AI Progress", "summary": "Researchers credit self-improvement loops for major capability jumps in recent AI systems.", "why_it_matters": "Shows how post-training and autonomous self-improvement shape frontier model scaling.", "bullets": ["Focuses on self-improvement techniques driving recent model gains.", "Raises ongoing discussions around evaluation, reliability, and safety."], "source_title": "Emergent", "source_uri": "https://emergent.sh/news/deepmind-chief-ai-leap-driven-self"},
    {"id": 7, "beat": "🤖 Tech & AI", "headline": "Markets & Analysts Debate AI Valuations, Productivity & Global Impact", "summary": "Tech coverage examines AI market swings, IPO dynamics, and economic ripple effects worldwide.", "why_it_matters": "Connects rapid AI adoption to financial markets, labor shifts, and regulation.", "bullets": ["Investors weigh AI infrastructure spending against near-term returns.", "Policymakers and institutions track broader economic and institutional effects."], "source_title": "The Guardian", "source_uri": "https://www.theguardian.com/technology/2026/nov/29/anthropic-ipo-business-productivity-inequality"},
    {"id": 8, "beat": "🚀 Science & Space", "headline": "NASA Rolls Out Northrop Grumman CRS-25 Ahead of Station Resupply", "summary": "Teams prepared the CRS-25 resupply mission at the pad while monitoring weather rules for launch.", "why_it_matters": "Keeps International Space Station crew supplies, science experiments, and hardware moving.", "bullets": ["CRS-25 supports orbital resupply operations for the ISS.", "Launch teams monitor upper-level cloud cover and weather windows."], "source_title": "NASA", "source_uri": "https://www.nasa.gov/blogs/spacestation/2026/11/28/nasa-rolls-toward-northrop-grumman-crs-25-launch-with-pad-arrival/"},
    {"id": 9, "beat": "🚀 Science & Space", "headline": "Atmospheric Dust Grains Offer Clues to Outer Solar System Water", "summary": "Analysis of 12 high-altitude dust grains points to distinct water reservoirs in the early solar system.", "why_it_matters": "Helps scientists reconstruct how giant planets shaped chemical mixing during planet formation.", "bullets": ["Researchers examined heavy oxygen signatures in microscopic dust grains.", "Findings point to limited mixing between outer and inner solar system reservoirs."], "source_title": "Space.com", "source_uri": "https://www.space.com/astronomy/solar-system/12-grains-of-dust-found-high-in-earths-atmosphere-reveal-secrets-of-water-at-the-edge-of-the-solar-system"},
    {"id": 10, "beat": "🏏 Sports", "headline": "Jurel Hits 88 in Christchurch Test as New Zealand Build 243-Run Lead", "summary": "Dhruv Jurel scored 88 for India, while New Zealand moved ahead with a 243-run overall lead in the second Test.", "why_it_matters": "Sets up a tense final stretch in the Christchurch Test match.", "bullets": ["Jurel anchored India's resistance before falling short of a century.", "New Zealand extended their lead to 243 runs by stumps."], "source_title": "The New Indian Express", "source_uri": "https://www.newindianexpress.com/sport/cricket/2026/Nov/29/jurel-shows-his-mettle-with-88-but-new-zealand-extend-lead-to-243-runs-in-second-test-against-india"},
    {"id": 11, "beat": "🏏 Sports", "headline": "England Edge Australia by Seven Runs in Thriller T20 International", "summary": "England held off Australia in a tight finish to seal a seven-run T20 international victory.", "why_it_matters": "Adds another tight white-ball finish between two major cricketing rivals.", "bullets": ["England defended a tight total in the closing overs.", "Bowlers held nerve under pressure to clinch the seven-run win."], "source_title": "The Guardian", "source_uri": "https://www.theguardian.com/sport/live/2026/nov/29/australia-v-england-fourth-cricket-t20-international-live"},
    {"id": 12, "beat": "🏏 Sports", "headline": "India Win Women's Asian Champions Trophy & Sweep World Junior Chess", "summary": "Indian athletes celebrated major wins across women's hockey and the U20 World Chess Championships.", "why_it_matters": "Highlights strong competitive depth across Indian team and individual sports.", "bullets": ["Women's hockey claimed another Asian Champions Trophy crown.", "Indian players delivered a double title sweep at the World Junior Chess Championships."], "source_title": "The Indian Awaaz", "source_uri": "https://theindianawaaz.com/top-headlines-that-matter-today-nov-29-2026/"},
]

TEXT_EXTENSIONS = {
    ".py", ".cpp", ".cc", ".c", ".h", ".hpp", ".js", ".ts", ".jsx", ".tsx",
    ".html", ".css", ".json", ".md", ".txt", ".csv", ".sql", ".yaml", ".yml", ".toml", ".ini",
}


def navigate_to(view_name: str) -> None:
    st.session_state.view = view_name
    st.session_state._pending_nav = view_name


def normalize_unlocked_plans(sub: dict) -> list[str]:
    raw = sub.get("unlocked_plans")
    if not isinstance(raw, list):
        raw = ["Free"]
    cleaned = [p for p in PLAN_ORDER if p in raw]
    if "Free" not in cleaned:
        cleaned.insert(0, "Free")
    active = sub.get("plan", "Free")
    if active in PLANS and active not in cleaned:
        cleaned.append(active)
    return [p for p in PLAN_ORDER if p in cleaned]


def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            sub = {**DEFAULT_DATA["subscription"], **loaded.get("subscription", {})}
            if sub.get("plan") not in PLANS:
                sub["plan"] = "Free"
            sub["unlocked_plans"] = normalize_unlocked_plans(sub)
            if sub["plan"] not in sub["unlocked_plans"]:
                sub["plan"] = sub["unlocked_plans"][-1]
            settings = {**DEFAULT_DATA["settings"], **loaded.get("settings", {})}
            if settings.get("prompt_mode") not in PROMPT_MODES:
                settings["prompt_mode"] = "Medium"
            return {
                "profile": {**DEFAULT_DATA["profile"], **loaded.get("profile", {})},
                "subscription": sub,
                "settings": settings,
                "chats": loaded.get("chats", []),
            }
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_DATA))


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_allowed_models(plan_name: str) -> list[str]:
    return PLANS.get(plan_name, PLANS["Free"])["models"]


def enforce_plan_and_model(data: dict) -> None:
    sub = data["subscription"]
    sub["unlocked_plans"] = normalize_unlocked_plans(sub)
    if sub.get("plan") not in sub["unlocked_plans"]:
        sub["plan"] = "Free"
    allowed = get_allowed_models(sub["plan"])
    if data["settings"].get("model") not in allowed:
        data["settings"]["model"] = allowed[0]


def switch_owned_plan(data: dict, target_plan: str) -> bool:
    sub = data["subscription"]
    unlocked = normalize_unlocked_plans(sub)
    if target_plan not in unlocked:
        return False
    sub["plan"] = target_plan
    enforce_plan_and_model(data)
    save_data(data)
    return True


def create_new_chat(data: dict) -> str:
    chat_id = datetime.now().strftime("%Y%m%d%H%M%S%f")
    new_chat = {
        "id": chat_id,
        "title": "New Chat",
        "created_at": datetime.now().strftime("%b %d, %H:%M"),
        "messages": [],
    }
    data["chats"].insert(0, new_chat)
    save_data(data)
    return chat_id


def create_temp_chat() -> dict:
    return {
        "id": f"temp_{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "title": "Temporary Chat",
        "created_at": datetime.now().strftime("%b %d, %H:%M"),
        "messages": [],
        "temp": True,
    }


def get_active_chat(data: dict) -> dict:
    if st.session_state.get("temp_mode"):
        if not st.session_state.get("temp_chat"):
            st.session_state.temp_chat = create_temp_chat()
        return st.session_state.temp_chat

    active_id = st.session_state.get("active_chat_id")
    for chat in data["chats"]:
        if chat["id"] == active_id:
            return chat
    if not data["chats"]:
        new_id = create_new_chat(data)
        st.session_state.active_chat_id = new_id
        return data["chats"][0]
    st.session_state.active_chat_id = data["chats"][0]["id"]
    return data["chats"][0]


def generate_chat_title(client: genai.Client | None, messages: list, model_name: str) -> str:
    if not messages:
        return "New Chat"
    first_user = next((m["content"] for m in messages if m["role"] == "user"), "New Chat")
    fallback = " ".join(first_user.split())[:36] + ("..." if len(first_user.split()) > 6 else "")
    if not client:
        return fallback

    snippet = "\n".join(
        f"{m['role'].upper()}: {m['content'][:300]}" for m in messages[:4]
    )
    try:
        res = client.models.generate_content(
            model=model_name,
            contents=(
                "Create a concise, descriptive 3 to 5 word title summarizing this chat conversation. "
                "Return ONLY the title text without quotes, markdown, or trailing punctuation.\n\n"
                f"{snippet}"
            ),
        )
        title = (res.text or "").strip().strip('"\'#*')
        return title[:45] if title else fallback
    except Exception:
        return fallback


def build_system_instruction(
    profile: dict,
    search_mode: bool,
    library_key: str | None,
    plan_name: str,
    prompt_mode: str,
) -> str:
    name = profile.get("name", "").strip()
    role = profile.get("role", "").strip()
    custom = profile.get("custom_instructions", "").strip()
    parts = ["You are AuraAI, a smart, helpful conversational assistant."]

    mode_meta = PROMPT_MODES.get(prompt_mode, PROMPT_MODES["Medium"])
    parts.append(f"Response mode ({prompt_mode}): {mode_meta['instruction']}")

    if plan_name == "Aura Pro":
        parts.append("Provide thorough, high-clarity explanations and well-structured reasoning.")
    if library_key and library_key in LIBRARIES:
        parts.append(LIBRARIES[library_key]["system_hint"])
    if search_mode:
        parts.append(
            "You are currently in Search Engine Mode. Use Google Search to provide up-to-date, factual, well-organized answers with key takeaways."
        )
    if name:
        parts.append(f"The user's name is {name}.")
    if role:
        parts.append(f"User context/role: {role}.")
    if custom:
        parts.append(f"User instructions: {custom}")
    return " ".join(parts)


def detect_mime_type(filename: str, fallback_mime: str | None) -> str:
    if fallback_mime and fallback_mime != "application/octet-stream":
        return fallback_mime
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"


def build_parts_from_message(msg: dict) -> list[types.Part]:
    parts: list[types.Part] = []
    for att in msg.get("attachments", []):
        raw_bytes = att.get("bytes")
        mime_type = att.get("mime_type") or "application/octet-stream"
        name = att.get("name") or "attachment"
        if not raw_bytes:
            continue
        ext = os.path.splitext(name.lower())[1]
        if mime_type.startswith("image/") or mime_type.startswith("video/") or mime_type == "application/pdf":
            parts.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))
        elif mime_type.startswith("text/") or ext in TEXT_EXTENSIONS:
            try:
                decoded = raw_bytes.decode("utf-8", errors="replace")[:20000]
                parts.append(
                    types.Part.from_text(text=f"[Attached File: {name}]\n```\n{decoded}\n```")
                )
            except Exception:
                parts.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))
        else:
            parts.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))

    if msg.get("content"):
        parts.append(types.Part.from_text(text=msg["content"]))
    return parts


def transcribe_audio(
    client: genai.Client, audio_bytes: bytes, mime_type: str, model_name: str
) -> str:
    response = client.models.generate_content(
        model=model_name,
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/wav"),
            "Transcribe this spoken audio accurately into plain text. Return only the exact words spoken without extra commentary.",
        ],
    )
    return (response.text or "").strip()


def parse_stories_from_briefing(
    raw_text: str, label: str, sources: list[dict], num_stories: int
) -> list[dict]:
    parsed: list[dict] = []
    blocks = re.split(r"(?m)^(?:#{2,4}|\d+[\.\)])\s+", raw_text.strip())
    for blk in blocks:
        blk = blk.strip()
        if not blk or blk.lower().startswith("give me a"):
            continue
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if not lines:
            continue
        headline = re.sub(r"^[\d\.\)\-\*\s]+", "", lines[0]).strip("* ")
        bullets = []
        why_matters = ""
        for ln in lines[1:]:
            clean_ln = re.sub(r"^[\-\*•]\s*", "", ln).strip()
            if not clean_ln:
                continue
            if "why it matters" in clean_ln.lower():
                why_matters = re.sub(r"^\*?Why it matters\*?:\s*", "", clean_ln, flags=re.IGNORECASE).strip("* ")
            else:
                bullets.append(clean_ln.strip("* "))
        summary = " ".join(bullets[:2]) if bullets else headline
        if headline and len(headline) > 4:
            parsed.append(
                {
                    "id": len(parsed) + 1,
                    "beat": label,
                    "headline": headline,
                    "summary": summary,
                    "why_it_matters": why_matters or "Key update in today's vertical wire.",
                    "bullets": bullets,
                }
            )
        if len(parsed) >= num_stories:
            break

    for idx, st_item in enumerate(parsed):
        if idx < len(sources):
            st_item["source_title"] = sources[idx]["title"]
            st_item["source_uri"] = sources[idx]["uri"]
        else:
            st_item["source_title"] = "Google Search"
            st_item["source_uri"] = ""
    return parsed


def fetch_news_briefing(
    client: genai.Client, topic_query: str, model_name: str, num_stories: int, label: str = "AuraNEWS"
) -> tuple[str, list, list[dict]]:
    sources_out = []
    seen_uris = set()
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are AuraNEWS, a high-volume vertical news wire engine. "
            f"Use Google Search to gather diverse current stories and present {num_stories} distinct stories. "
            "Format EVERY story starting with '### <Headline>' followed by 2 concise bullet facts and a final bullet starting with '**Why it matters:** <1 sentence>'."
        ),
        temperature=0.35,
        max_output_tokens=8192,
        tools=[{"google_search": {}}],
    )
    response = client.models.generate_content(
        model=model_name,
        contents=(
            f"Give me a large vertical news briefing with {num_stories} distinct stories on: {topic_query}. "
            "Include wide coverage across topics, regions, science, tech, and sports."
        ),
        config=config,
    )
    if getattr(response, "candidates", None):
        for cand in response.candidates:
            gm = getattr(cand, "grounding_metadata", None)
            if gm and getattr(gm, "grounding_chunks", None):
                for gc in gm.grounding_chunks:
                    web = getattr(gc, "web", None)
                    if web and getattr(web, "uri", None) and web.uri not in seen_uris:
                        seen_uris.add(web.uri)
                        sources_out.append(
                            {"title": getattr(web, "title", None) or web.uri, "uri": web.uri}
                        )
    body_text = (response.text or "").strip()
    stories = parse_stories_from_briefing(body_text, label, sources_out, num_stories)
    return body_text, sources_out, stories


def stream_gemini_response(
    client: genai.Client,
    messages: list,
    settings: dict,
    profile: dict,
    sources_out: list,
    library_key: str | None = None,
    plan_name: str = "Free",
):
    contents = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        msg_parts = build_parts_from_message(msg)
        if msg_parts:
            contents.append(types.Content(role=role, parts=msg_parts))

    allowed_models = get_allowed_models(plan_name)
    chosen_model = settings.get("model", allowed_models[0])
    if chosen_model not in allowed_models:
        chosen_model = allowed_models[0]

    prompt_mode = settings.get("prompt_mode", "Medium")
    mode_cfg = PROMPT_MODES.get(prompt_mode, PROMPT_MODES["Medium"])
    search_mode = bool(settings.get("use_search"))
    tools = [{"google_search": {}}] if search_mode else None
    config = types.GenerateContentConfig(
        system_instruction=build_system_instruction(profile, search_mode, library_key, plan_name, prompt_mode),
        temperature=float(settings.get("temperature", 0.7)),
        max_output_tokens=mode_cfg["max_tokens"],
        tools=tools,
    )

    stream = client.models.generate_content_stream(
        model=chosen_model,
        contents=contents,
        config=config,
    )
    seen_uris = set()
    for chunk in stream:
        if chunk.candidates:
            gm = getattr(chunk.candidates[0], "grounding_metadata", None)
            if gm and getattr(gm, "grounding_chunks", None):
                for gc in gm.grounding_chunks:
                    web = getattr(gc, "web", None)
                    if web and getattr(web, "uri", None) and web.uri not in seen_uris:
                        seen_uris.add(web.uri)
                        sources_out.append(
                            {"title": getattr(web, "title", None) or web.uri, "uri": web.uri}
                        )
        if chunk.text:
            yield chunk.text


def submit_prompt(
    prompt: str,
    active_chat: dict,
    data: dict,
    client: genai.Client | None,
    library_key: str | None = None,
    attachments: list[dict] | None = None,
) -> None:
    atts = attachments or []
    effective_prompt = prompt.strip() if prompt else ""
    if not effective_prompt and atts:
        effective_prompt = "Analyze the attached item(s)."
    if not effective_prompt:
        return

    is_temp = bool(active_chat.get("temp"))
    is_first_exchange = active_chat["title"] in ("New Chat", "Temporary Chat") and len(active_chat["messages"]) == 0
    plan_name = data["subscription"].get("plan", "Free")

    if not is_temp and is_first_exchange:
        clean_title = " ".join(effective_prompt.split())
        active_chat["title"] = clean_title[:36] + ("..." if len(clean_title) > 36 else "")

    user_record = {"role": "user", "content": effective_prompt}
    if atts:
        user_record["attachment_names"] = [f"{a['label']}: {a['name']}" for a in atts]
        user_record["attachments"] = atts

    active_chat["messages"].append(user_record)
    if not is_temp:
        save_data(data)

    with st.chat_message("user"):
        st.markdown(effective_prompt)
        if user_record.get("attachment_names"):
            st.caption("📎 " + " · ".join(user_record["attachment_names"]))

    with st.chat_message("assistant"):
        if not client:
            err_msg = "Cannot fetch response because `GEMINI_API_KEY` is not configured in `.env`."
            st.error(err_msg)
            active_chat["messages"].append({"role": "assistant", "content": err_msg})
            if not is_temp:
                save_data(data)
        else:
            collected_sources = []
            try:
                full_reply = st.write_stream(
                    stream_gemini_response(
                        client=client,
                        messages=active_chat["messages"],
                        settings=data["settings"],
                        profile=data["profile"],
                        sources_out=collected_sources,
                        library_key=library_key,
                        plan_name=plan_name,
                    )
                )
                reply_text = full_reply if isinstance(full_reply, str) else str(full_reply)
                msg_record = {"role": "assistant", "content": reply_text}
                if collected_sources:
                    msg_record["sources"] = collected_sources
                active_chat["messages"].append(msg_record)

                if not is_temp and is_first_exchange:
                    active_chat["title"] = generate_chat_title(
                        client=client,
                        messages=active_chat["messages"],
                        model_name=data["settings"].get("model", "gemini-3.5-flash-lite"),
                    )
                    save_data(data)

                st.session_state.attach_drawer_open = False
                st.session_state.saved_attachments = []
                st.session_state.uploader_nonce += 1
                st.rerun()
            except Exception as exc:
                err_text = f"**API Error:** `{exc}`"
                st.error(err_text)
                active_chat["messages"].append({"role": "assistant", "content": err_text})
                if not is_temp:
                    save_data(data)


st.set_page_config(page_title="AuraAI", page_icon=AURA_SYMBOL, layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .block-container {
        padding-top: 1.6rem !important;
        padding-bottom: 5.5rem !important;
    }

    .aura-brand-mark {
        display: inline-flex;
        align-items: center;
        gap: 0.48rem;
        font-size: 1.28rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        background: linear-gradient(135deg, #38bdf8 0%, #a855f7 55%, #2dd4bf 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .aura-status-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.45rem;
        margin-top: 0.25rem;
        margin-bottom: 0.75rem;
    }

    .aura-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 500;
        background: rgba(56, 189, 248, 0.08);
        border: 1px solid rgba(56, 189, 248, 0.22);
        color: #cbe7f8;
    }

    .aura-pill-accent {
        background: rgba(168, 85, 247, 0.12);
        border: 1px solid rgba(168, 85, 247, 0.32);
        color: #e9d5ff;
    }

    .aura-pill-warn {
        background: rgba(45, 212, 191, 0.1);
        border: 1px solid rgba(45, 212, 191, 0.3);
        color: #99f6e4;
    }

    .aura-hero-card {
        padding: 1.35rem 1.5rem;
        border-radius: 16px;
        background: linear-gradient(145deg, rgba(56, 189, 248, 0.08), rgba(168, 85, 247, 0.06));
        border: 1px solid rgba(56, 189, 248, 0.2);
        margin-bottom: 1.15rem;
    }

    .aura-hero-title {
        font-size: 1.2rem;
        font-weight: 600;
        margin-bottom: 0.3rem;
        color: #eef3fc;
    }

    .aura-hero-sub {
        font-size: 0.88rem;
        color: #9aa8c4;
        margin: 0;
    }

    .gnews-story-card {
        padding: 0.95rem 1.1rem;
        border-radius: 14px;
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.2);
        margin-bottom: 0.55rem;
    }

    .gnews-story-meta {
        font-size: 0.74rem;
        color: #38bdf8;
        font-weight: 500;
        margin-bottom: 0.28rem;
    }

    .gnews-story-title {
        font-size: 1.03rem;
        font-weight: 600;
        color: #f8fafc;
        margin-bottom: 0.35rem;
    }

    .gnews-story-why {
        font-size: 0.84rem;
        color: #cbd5e1;
        margin-top: 0.3rem;
    }

    .st-key-mini_plus_btn button {
        width: 34px !important;
        height: 34px !important;
        min-height: 34px !important;
        padding: 0 !important;
        border-radius: 50% !important;
        font-size: 1.1rem !important;
        line-height: 1 !important;
        border: 1px solid rgba(56, 189, 248, 0.38) !important;
        background: rgba(56, 189, 248, 0.09) !important;
        transition: all 0.15s ease !important;
    }

    .st-key-mini_plus_btn button:hover {
        border-color: #a855f7 !important;
        background: rgba(168, 85, 247, 0.16) !important;
        transform: translateY(-1px);
    }

    [data-testid="stChatMessage"] {
        border-radius: 14px;
        padding: 0.35rem 0.6rem;
    }

    [data-testid="stChatInput"] textarea {
        border-radius: 14px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "aura_data" not in st.session_state:
    st.session_state.aura_data = load_data()
if "temp_mode" not in st.session_state:
    st.session_state.temp_mode = False
if "temp_chat" not in st.session_state:
    st.session_state.temp_chat = None
if "active_library" not in st.session_state:
    st.session_state.active_library = None
if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None
if "pending_library_prompt" not in st.session_state:
    st.session_state.pending_library_prompt = None
if "news_briefing" not in st.session_state:
    st.session_state.news_briefing = None
if "view" not in st.session_state:
    st.session_state.view = "Chat"
if "_pending_nav" not in st.session_state:
    st.session_state._pending_nav = None
if "last_audio_bytes" not in st.session_state:
    st.session_state.last_audio_bytes = None
if "renaming_chat_id" not in st.session_state:
    st.session_state.renaming_chat_id = None
if "attach_drawer_open" not in st.session_state:
    st.session_state.attach_drawer_open = False
if "attach_category" not in st.session_state:
    st.session_state.attach_category = "Images"
if "saved_attachments" not in st.session_state:
    st.session_state.saved_attachments = []
if "uploader_nonce" not in st.session_state:
    st.session_state.uploader_nonce = 0

data = st.session_state.aura_data
enforce_plan_and_model(data)
current_plan = data["subscription"].get("plan", "Free")
unlocked_plans = normalize_unlocked_plans(data["subscription"])
current_mode = data["settings"].get("prompt_mode", "Medium")
current_model = data["settings"].get("model", "gemini-3.5-flash-lite")

active_chat = get_active_chat(data)
if not st.session_state.temp_mode:
    st.session_state.active_chat_id = active_chat["id"]

api_key = os.getenv("GEMINI_API_KEY")
client = None
if api_key and api_key != "your_actual_api_key_here":
    client = genai.Client(api_key=api_key)

# --- Sidebar ---
with st.sidebar:
    st.markdown(
        f'<div class="aura-brand-mark">{AURA_SYMBOL} AuraAI</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"**{data['profile']['name']}** · {current_plan} · `{current_model}`"
    )

    if len(unlocked_plans) > 1:
        picked_tier = st.pills(
            "Active Tier",
            options=unlocked_plans,
            default=current_plan,
            selection_mode="single",
            key="sidebar_tier_pills",
        )
        if picked_tier and picked_tier != current_plan:
            switch_owned_plan(data, picked_tier)
            st.rerun()

    nav_options = ["Chat", "AuraNEWS", "Libraries", "Upgrade", "Settings & Profile"]
    if st.session_state._pending_nav is not None:
        st.session_state["nav_radio"] = st.session_state._pending_nav
        st.session_state._pending_nav = None
    elif "nav_radio" not in st.session_state:
        st.session_state["nav_radio"] = (
            st.session_state.view if st.session_state.view in nav_options else "Chat"
        )

    nav_choice = st.radio(
        "Navigation",
        nav_options,
        key="nav_radio",
        label_visibility="collapsed",
    )
    st.session_state.view = nav_choice

    st.divider()

    col_new, col_temp = st.columns(2)
    with col_new:
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            st.session_state.temp_mode = False
            st.session_state.temp_chat = None
            new_id = create_new_chat(data)
            st.session_state.active_chat_id = new_id
            st.session_state.renaming_chat_id = None
            navigate_to("Chat")
            st.rerun()
    with col_temp:
        temp_label = "Exit Temp" if st.session_state.temp_mode else "🕵️ Temp Chat"
        if st.button(temp_label, use_container_width=True):
            if st.session_state.temp_mode:
                st.session_state.temp_mode = False
                st.session_state.temp_chat = None
            else:
                st.session_state.temp_mode = True
                st.session_state.temp_chat = create_temp_chat()
            st.session_state.renaming_chat_id = None
            navigate_to("Chat")
            st.rerun()

    if st.session_state.temp_mode:
        st.caption("🕵️ **Temporary Chat active** — not saved to disk or chat history.")

    search_query = st.text_input("🔍 Search chats", placeholder="Search titles or messages...")

    st.subheader("Saved Chats")
    q = search_query.strip().lower()
    matching_chats = []
    for chat in data["chats"]:
        title_match = q in chat["title"].lower()
        body_match = any(q in m.get("content", "").lower() for m in chat.get("messages", []))
        if not q or title_match or body_match:
            matching_chats.append(chat)

    if not matching_chats:
        st.info("No matching chats found.")
    else:
        for chat in matching_chats:
            col1, col2 = st.columns([5, 1])
            is_current = (
                not st.session_state.temp_mode
                and chat["id"] == active_chat["id"]
                and st.session_state.view == "Chat"
            )
            label = f"{'▸ ' if is_current else ''}{chat['title']}"
            with col1:
                if st.button(label, key=f"open_{chat['id']}", use_container_width=True):
                    st.session_state.temp_mode = False
                    st.session_state.temp_chat = None
                    st.session_state.active_chat_id = chat["id"]
                    st.session_state.renaming_chat_id = None
                    navigate_to("Chat")
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"del_{chat['id']}", help="Delete chat"):
                    data["chats"] = [c for c in data["chats"] if c["id"] != chat["id"]]
                    if not data["chats"]:
                        new_id = create_new_chat(data)
                        st.session_state.active_chat_id = new_id
                    elif st.session_state.active_chat_id == chat["id"]:
                        st.session_state.active_chat_id = data["chats"][0]["id"]
                    st.session_state.renaming_chat_id = None
                    save_data(data)
                    st.rerun()


# --- Main View 1: Chat ---
if st.session_state.view == "Chat":
    is_temp = bool(active_chat.get("temp"))
    top_left, top_mid, top_right = st.columns([3.6, 1.4, 1])

    with top_left:
        if not is_temp and st.session_state.renaming_chat_id == active_chat["id"]:
            r_col1, r_col2, r_col3, r_col4 = st.columns([4, 1, 1, 1])
            with r_col1:
                edited_title = st.text_input(
                    "Rename chat",
                    value=active_chat["title"],
                    label_visibility="collapsed",
                    key=f"rename_input_{active_chat['id']}",
                )
            with r_col2:
                if st.button("✅", help="Save title", use_container_width=True):
                    clean = edited_title.strip()
                    if clean:
                        active_chat["title"] = clean
                        save_data(data)
                    st.session_state.renaming_chat_id = None
                    st.rerun()
            with r_col3:
                if st.button("✨", help="Auto-generate title from chat", use_container_width=True):
                    active_chat["title"] = generate_chat_title(
                        client,
                        active_chat["messages"],
                        current_model,
                    )
                    save_data(data)
                    st.session_state.renaming_chat_id = None
                    st.rerun()
            with r_col4:
                if st.button("✖️", help="Cancel", use_container_width=True):
                    st.session_state.renaming_chat_id = None
                    st.rerun()
        else:
            t_col1, t_col2 = st.columns([6.5, 1])
            with t_col1:
                header_title = (
                    f"🕵️ {active_chat['title']}" if is_temp else active_chat["title"]
                )
                st.header(header_title)
            with t_col2:
                st.write("")
                if not is_temp and st.button("✏️", help="Rename chat title"):
                    st.session_state.renaming_chat_id = active_chat["id"]
                    st.rerun()

        pills_html = [
            f'<span class="aura-pill">{"Temporary" if is_temp else active_chat["created_at"]}</span>',
            f'<span class="aura-pill">{current_plan}</span>',
            f'<span class="aura-pill aura-pill-accent">Mode: {current_mode}</span>',
            f'<span class="aura-pill">{len(active_chat["messages"])} msgs</span>',
        ]
        if st.session_state.active_library:
            pills_html.append(
                f'<span class="aura-pill aura-pill-accent">📚 {st.session_state.active_library}</span>'
            )
        if data["settings"].get("use_search"):
            pills_html.append('<span class="aura-pill aura-pill-warn">🌐 Live Search</span>')

        st.markdown(
            f'<div class="aura-status-bar">{"".join(pills_html)}</div>',
            unsafe_allow_html=True,
        )

    with top_mid:
        st.write("")
        search_toggle = st.toggle(
            "🌐 Search Engine Mode",
            value=bool(data["settings"].get("use_search", False)),
            help="Ground answers with live Google Search results and citations",
        )
        if search_toggle != data["settings"].get("use_search", False):
            data["settings"]["use_search"] = search_toggle
            if not is_temp:
                save_data(data)

    with top_right:
        st.write("")
        md_export = "\n\n".join(
            f"**{'You' if m['role'] == 'user' else 'AuraAI'}:** {m['content']}"
            for m in active_chat["messages"]
        )
        st.download_button(
            "⬇️ Export MD",
            data=md_export or "# Empty Chat",
            file_name=f"{active_chat['title'][:25].strip() or 'aura_chat'}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    if is_temp:
        st.warning("🕵️ **Temporary Chat:** Messages in this chat are kept only in memory and will not be saved to history.")
    if st.session_state.active_library:
        lib_c1, lib_c2 = st.columns([5, 1])
        with lib_c1:
            st.caption(f"📚 Active Library Lens: **{st.session_state.active_library}**")
        with lib_c2:
            if st.button("Clear Lens", key="clear_lib_lens"):
                st.session_state.active_library = None
                st.rerun()

    if not client:
        st.error("`GEMINI_API_KEY` is missing in `.env`. Add your key, save `.env`, and restart Streamlit.")

    if not active_chat["messages"]:
        st.markdown(
            f"""
            <div class="aura-hero-card">
                <div class="aura-hero-title">{AURA_SYMBOL} Welcome back, {data['profile']['name']}</div>
                <p class="aura-hero-sub">
                    Ask anything, switch depth with <b>Low / Medium / High</b>, tap <b>＋</b> to attach images, files, or videos, or toggle <b>Search Engine Mode</b>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for msg in active_chat["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("attachment_names"):
                st.caption("📎 " + " · ".join(msg["attachment_names"]))
            if msg.get("sources"):
                with st.expander(f"🔗 Web Sources ({len(msg['sources'])})"):
                    for src in msg["sources"]:
                        st.markdown(f"- [{src['title']}]({src['uri']})")

    if st.session_state.pending_library_prompt:
        pending_q = st.session_state.pending_library_prompt
        with st.container(border=True):
            st.warning(
                f"🔬 **High Mode Recommended:** Library starter prompts need step-by-step depth, and you are currently in **{current_mode}** mode.\n\n"
                f"**Prompt:** *{pending_q}*"
            )
            al_c1, al_c2, al_c3 = st.columns([2.2, 2.2, 1])
            with al_c1:
                if st.button("🔬 Switch to High & Send", type="primary", use_container_width=True):
                    data["settings"]["prompt_mode"] = "High"
                    if not is_temp:
                        save_data(data)
                    st.session_state.queued_prompt = pending_q
                    st.session_state.pending_library_prompt = None
                    st.rerun()
            with al_c2:
                if st.button(f"Send in {current_mode} Mode", use_container_width=True):
                    st.session_state.queued_prompt = pending_q
                    st.session_state.pending_library_prompt = None
                    st.rerun()
            with al_c3:
                if st.button("Dismiss", use_container_width=True):
                    st.session_state.pending_library_prompt = None
                    st.rerun()

    with st.expander("🎙️ Voice Input (Speech-to-Text)", expanded=False):
        st.caption("Use `http://localhost:8501` with microphone permission allowed in your browser.")
        audio_val = st.audio_input("Record your voice message", key="voice_recorder")

    spoken_prompt = None
    if audio_val is not None:
        raw_bytes = audio_val.getvalue()
        audio_mime = getattr(audio_val, "type", None) or "audio/wav"
        if len(raw_bytes) < 1000:
            st.warning("Recording was too short or empty. Please speak for at least 1–2 seconds.")
        elif raw_bytes != st.session_state.last_audio_bytes:
            st.session_state.last_audio_bytes = raw_bytes
            if client:
                with st.spinner("Transcribing your voice..."):
                    try:
                        spoken_prompt = transcribe_audio(
                            client=client,
                            audio_bytes=raw_bytes,
                            mime_type=audio_mime,
                            model_name=current_model,
                        )
                        if not spoken_prompt:
                            st.warning("No speech detected in the recording. Try again.")
                    except Exception as exc:
                        st.error(f"Speech-to-text API error: `{exc}`")

    nonce = st.session_state.uploader_nonce
    p_col_plus, p_col_mode, p_col_hint = st.columns([0.42, 2.38, 3.2])

    with p_col_plus:
        st.write("")
        if st.button("＋", key="mini_plus_btn", help="Upload Images, Files, or Videos"):
            st.session_state.attach_drawer_open = not st.session_state.attach_drawer_open
            st.rerun()

    with p_col_mode:
        selected_mode = st.pills(
            "Response Mode",
            options=["Low", "Medium", "High"],
            default=current_mode,
            selection_mode="single",
            key="prompt_mode_pills",
        )
        effective_mode = selected_mode or current_mode
        if effective_mode != current_mode:
            data["settings"]["prompt_mode"] = effective_mode
            current_mode = effective_mode
            if not is_temp:
                save_data(data)

    with p_col_hint:
        mode_hint_map = {
            "Low": "⚡ **Low:** Short, concise, direct answers.",
            "Medium": "⚖️ **Medium:** Balanced, clear explanations.",
            "High": "🔬 **High:** Deep, thorough, detailed breakdowns.",
        }
        st.write("")
        st.caption(mode_hint_map.get(current_mode, ""))

    if st.session_state.attach_drawer_open:
        with st.container(border=True):
            opt_choice = st.radio(
                "Upload Type",
                ["Images", "Files", "Videos"],
                horizontal=True,
                index=["Images", "Files", "Videos"].index(st.session_state.attach_category),
                key="attach_category_radio",
            )
            st.session_state.attach_category = opt_choice

            if opt_choice == "Images":
                picked = st.file_uploader(
                    "Upload Images",
                    type=["png", "jpg", "jpeg", "webp", "gif"],
                    accept_multiple_files=True,
                    key=f"picker_images_{nonce}",
                )
                label_prefix = "Image"
            elif opt_choice == "Files":
                picked = st.file_uploader(
                    "Upload Files (PDF, Code, Text, CSV, JSON, Markdown)",
                    type=["pdf", "txt", "md", "py", "cpp", "c", "h", "js", "html", "css", "json", "csv", "sql", "yaml", "yml"],
                    accept_multiple_files=True,
                    key=f"picker_files_{nonce}",
                )
                label_prefix = "File"
            else:
                picked = st.file_uploader(
                    "Upload Videos",
                    type=["mp4", "mov", "webm", "avi", "mkv"],
                    accept_multiple_files=True,
                    key=f"picker_videos_{nonce}",
                )
                label_prefix = "Video"

            if picked:
                existing_names = {a["name"] for a in st.session_state.saved_attachments}
                for uf in picked:
                    if uf.name not in existing_names:
                        st.session_state.saved_attachments.append(
                            {
                                "label": label_prefix,
                                "name": uf.name,
                                "mime_type": detect_mime_type(uf.name, getattr(uf, "type", None)),
                                "bytes": uf.getvalue(),
                            }
                        )
                        existing_names.add(uf.name)

    staged_attachments = st.session_state.saved_attachments
    if staged_attachments:
        att_c1, att_c2 = st.columns([5, 1])
        with att_c1:
            st.caption(
                "📎 Attached: "
                + ", ".join(f"**{a['label']}**: `{a['name']}`" for a in staged_attachments)
            )
        with att_c2:
            if st.button("Clear", key="clear_saved_atts", use_container_width=True):
                st.session_state.saved_attachments = []
                st.session_state.uploader_nonce += 1
                st.rerun()

    typed_prompt = st.chat_input(
        f"[{current_mode}] Search the web with AuraAI..."
        if data["settings"].get("use_search")
        else f"[{current_mode}] Message AuraAI..."
    )

    queued = st.session_state.queued_prompt
    if queued:
        st.session_state.queued_prompt = None

    prompt = spoken_prompt or typed_prompt or queued
    if prompt or (typed_prompt == "" and staged_attachments):
        submit_prompt(
            prompt=prompt or "",
            active_chat=active_chat,
            data=data,
            client=client,
            library_key=st.session_state.active_library,
            attachments=staged_attachments,
        )


# --- Main View 2: AuraNEWS (Pure Vertical Scroll Feed, High Story Count) ---
elif st.session_state.view == "AuraNEWS":
    default_story_limit = PLANS.get(current_plan, PLANS["Free"])["news_stories"]
    st.header("📰 AuraNEWS")
    st.caption(
        f"Vertical live news wire via Google Search · Current Plan: **{current_plan}** (default {default_story_limit} stories/fetch)"
    )

    if not client:
        st.error("`GEMINI_API_KEY` is missing in `.env`. Add your key, save `.env`, and restart Streamlit.")

    ctl_c1, ctl_c2, ctl_c3 = st.columns([2.2, 2.2, 1.6])
    with ctl_c1:
        beat_choice = st.selectbox("News Beat", list(NEWS_BEATS.keys()), index=0)
    with ctl_c2:
        custom_topic = st.text_input(
            "Optional Custom Topic / Keyword",
            placeholder="e.g., ISRO missions, semiconductor chips, chess...",
        )
    with ctl_c3:
        requested_stories = st.slider(
            "Stories per Fetch",
            min_value=10,
            max_value=40,
            value=default_story_limit,
            step=5,
        )

    query_to_run = custom_topic.strip() if custom_topic.strip() else NEWS_BEATS[beat_choice]
    display_label = custom_topic.strip() if custom_topic.strip() else beat_choice

    n_col1, n_col2 = st.columns([2.5, 2.5])
    with n_col1:
        fetch_clicked = st.button("📡 Fetch Latest Briefing", type="primary", use_container_width=True)
    with n_col2:
        discuss_clicked = st.button("💬 Discuss Briefing in Chat", use_container_width=True)

    if fetch_clicked and client:
        with st.spinner(f"Fetching {requested_stories} vertical stories for {display_label}..."):
            try:
                body_md, srcs, parsed_stories = fetch_news_briefing(
                    client=client,
                    topic_query=query_to_run,
                    model_name=current_model,
                    num_stories=requested_stories,
                    label=display_label,
                )
                st.session_state.news_briefing = {
                    "label": display_label,
                    "fetched_at": datetime.now().strftime("%b %d, %H:%M"),
                    "body": body_md,
                    "sources": srcs,
                    "stories": parsed_stories,
                }
            except Exception as exc:
                st.error(f"AuraNEWS error: `{exc}`")

    briefing = st.session_state.news_briefing

    if briefing:
        stories = briefing.get("stories") or []
        st.subheader(f"{briefing['label']} · {briefing['fetched_at']} ({len(stories)} stories)")
        st.caption("↕️ **Scroll vertically** through every story below")

        with st.container(height=680, border=True):
            if stories:
                for s in stories:
                    safe_head = s["headline"].replace("<", "&lt;").replace(">", "&gt;")
                    safe_why = s["why_it_matters"].replace("<", "&lt;").replace(">", "&gt;")
                    source_link = (
                        f' · <a href="{s["source_uri"]}" target="_blank" style="color:#38bdf8;text-decoration:none;">{s["source_title"]}</a>'
                        if s.get("source_uri")
                        else f' · {s.get("source_title", "Google Search")}'
                    )
                    st.markdown(
                        f'<div class="gnews-story-card">'
                        f'<div class="gnews-story-meta">#{s["id"]} · {s["beat"]}{source_link}</div>'
                        f'<div class="gnews-story-title">{safe_head}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    for b in s.get("bullets", []):
                        st.markdown(f"- {b}")
                    st.markdown(
                        f'<div class="gnews-story-why"><b>Why it matters:</b> {safe_why}</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("💬 Discuss Story", key=f"discuss_story_{s['id']}"):
                        st.session_state.temp_mode = False
                        st.session_state.temp_chat = None
                        new_id = create_new_chat(data)
                        target_chat = next(c for c in data["chats"] if c["id"] == new_id)
                        target_chat["title"] = f"News: {s['headline'][:28]}"
                        story_context = (
                            f"**{s['headline']}**\n\n"
                            + "\n".join(f"- {b}" for b in s.get("bullets", []))
                            + f"\n\n**Why it matters:** {s['why_it_matters']}"
                        )
                        target_chat["messages"].append(
                            {
                                "role": "assistant",
                                "content": story_context,
                                "sources": [{"title": s["source_title"], "uri": s["source_uri"]}] if s.get("source_uri") else [],
                            }
                        )
                        st.session_state.queued_prompt = f"Explain and break down this news story in detail: {s['headline']}"
                        save_data(data)
                        st.session_state.active_chat_id = new_id
                        navigate_to("Chat")
                        st.rerun()
                    st.divider()
            else:
                st.markdown(briefing["body"])

        if briefing.get("sources"):
            with st.expander(f"🔗 All Sources ({len(briefing['sources'])})"):
                for src in briefing["sources"]:
                    st.markdown(f"- [{src['title']}]({src['uri']})")

        if discuss_clicked:
            st.session_state.temp_mode = False
            st.session_state.temp_chat = None
            new_id = create_new_chat(data)
            target_chat = next(c for c in data["chats"] if c["id"] == new_id)
            target_chat["title"] = f"News: {briefing['label'][:28]}"
            target_chat["messages"].append(
                {
                    "role": "assistant",
                    "content": f"**AuraNEWS Briefing ({briefing['label']}):**\n\n{briefing['body']}",
                    "sources": briefing.get("sources", []),
                }
            )
            save_data(data)
            st.session_state.active_chat_id = new_id
            navigate_to("Chat")
            st.rerun()
    else:
        st.subheader(f"Vertical News Wire · {len(STARTER_VERTICAL_STORIES)} Starter Stories (Fetch for {requested_stories}+ Live Stories)")
        st.caption("↕️ **Scroll vertically** through the wire below, or click **Fetch Latest Briefing** for live stories")

        with st.container(height=680, border=True):
            for s in STARTER_VERTICAL_STORIES:
                safe_head = s["headline"].replace("<", "&lt;").replace(">", "&gt;")
                safe_why = s["why_it_matters"].replace("<", "&lt;").replace(">", "&gt;")
                source_link = (
                    f' · <a href="{s["source_uri"]}" target="_blank" style="color:#38bdf8;text-decoration:none;">{s["source_title"]}</a>'
                    if s.get("source_uri")
                    else ""
                )
                st.markdown(
                    f'<div class="gnews-story-card">'
                    f'<div class="gnews-story-meta">#{s["id"]} · {s["beat"]}{source_link}</div>'
                    f'<div class="gnews-story-title">{safe_head}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                for b in s.get("bullets", []):
                    st.markdown(f"- {b}")
                st.markdown(
                    f'<div class="gnews-story-why"><b>Why it matters:</b> {safe_why}</div>',
                    unsafe_allow_html=True,
                )
                if st.button("💬 Discuss Story", key=f"starter_discuss_{s['id']}"):
                    st.session_state.temp_mode = False
                    st.session_state.temp_chat = None
                    new_id = create_new_chat(data)
                    target_chat = next(c for c in data["chats"] if c["id"] == new_id)
                    target_chat["title"] = f"News: {s['headline'][:28]}"
                    story_context = (
                        f"**{s['headline']}**\n\n"
                        + "\n".join(f"- {b}" for b in s.get("bullets", []))
                        + f"\n\n**Why it matters:** {s['why_it_matters']}"
                    )
                    target_chat["messages"].append(
                        {
                            "role": "assistant",
                            "content": story_context,
                            "sources": [{"title": s["source_title"], "uri": s["source_uri"]}] if s.get("source_uri") else [],
                        }
                    )
                    st.session_state.queued_prompt = f"Explain and break down this news story in detail: {s['headline']}"
                    save_data(data)
                    st.session_state.active_chat_id = new_id
                    navigate_to("Chat")
                    st.rerun()
                st.divider()

        if discuss_clicked:
            st.info("Fetch a news briefing first, then click **Discuss Briefing in Chat**.")


# --- Main View 3: Libraries ---
elif st.session_state.view == "Libraries":
    st.header("📚 AuraAI Libraries")
    st.caption("Pick a subject library to apply a specialized study/work lens and launch ready-to-use prompts.")

    lib_names = list(LIBRARIES.keys())
    selected_lib = st.selectbox("Choose a Library", lib_names, index=0)
    lib_info = LIBRARIES[selected_lib]

    st.markdown(
        f"""
        <div class="aura-hero-card">
            <div class="aura-hero-title">{selected_lib}</div>
            <p class="aura-hero-sub">{lib_info['description']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    l_col1, l_col2 = st.columns([2, 2])
    with l_col1:
        if st.button(f"Activate {selected_lib} Lens in Chat", type="primary", use_container_width=True):
            st.session_state.active_library = selected_lib
            navigate_to("Chat")
            st.rerun()
    with l_col2:
        if st.button(f"Start Temporary Chat with {selected_lib}", use_container_width=True):
            st.session_state.temp_mode = True
            st.session_state.temp_chat = create_temp_chat()
            st.session_state.active_library = selected_lib
            navigate_to("Chat")
            st.rerun()

    st.divider()
    st.subheader("Starter Prompts")
    if current_mode != "High":
        st.info(
            f"💡 You are currently in **{current_mode}** mode. Clicking **Use Prompt** will prompt you to switch to **High** mode for complete answers."
        )

    for idx, starter in enumerate(lib_info["starters"]):
        s_col1, s_col2 = st.columns([5, 1.5])
        with s_col1:
            st.markdown(f"- {starter}")
        with s_col2:
            if st.button("Use Prompt", key=f"starter_{selected_lib}_{idx}", use_container_width=True):
                st.session_state.active_library = selected_lib
                if current_mode != "High":
                    st.session_state.pending_library_prompt = starter
                else:
                    st.session_state.queued_prompt = starter
                navigate_to("Chat")
                st.rerun()


# --- Main View 4: Upgrade (Owned Plans & Monthly Checkout) ---
elif st.session_state.view == "Upgrade":
    st.header("💎 Plans & Upgrade")
    st.caption(
        "Switch freely between the plans you already own, or unlock higher tiers below. Models are strictly locked to your active plan."
    )

    sub_info = data["subscription"]
    owned_summary = ", ".join(unlocked_plans)
    method_summary = (
        f" · **Method:** {sub_info['payment_method']}"
        + (f" ({sub_info['payment_detail']})" if sub_info.get("payment_detail") else "")
        if sub_info.get("payment_method") and current_plan != "Free"
        else ""
    )

    st.info(
        f"**Active Plan:** {current_plan} · **Unlocked Plans:** {owned_summary}{method_summary}"
        + (
            f" · **Next Renewal:** {sub_info['next_billing_date']}"
            if sub_info.get("next_billing_date") and current_plan != "Free"
            else ""
        )
    )

    plan_cols = st.columns(3)
    for idx, plan_name in enumerate(PLAN_ORDER):
        p_meta = PLANS[plan_name]
        is_owned = plan_name in unlocked_plans
        is_active_plan = current_plan == plan_name
        with plan_cols[idx]:
            with st.container(border=True):
                if is_active_plan:
                    status_tag = " · Active"
                elif is_owned:
                    status_tag = " · Unlocked"
                else:
                    status_tag = f" · 🔒 {p_meta['badge']}"

                st.subheader(f"{plan_name}{status_tag}")
                st.markdown(f"### ₹{p_meta['price_inr']} <small>/ month</small>", unsafe_allow_html=True)
                st.caption(p_meta["tagline"])
                for perk in p_meta["perks"]:
                    st.markdown(f"- ✅ {perk}")

                st.write("")
                if is_active_plan:
                    st.button(
                        "✓ Active Plan",
                        key=f"card_btn_{plan_name}",
                        disabled=True,
                        use_container_width=True,
                    )
                elif is_owned:
                    if st.button(
                        f"Switch to {plan_name}",
                        key=f"card_btn_{plan_name}",
                        use_container_width=True,
                    ):
                        switch_owned_plan(data, plan_name)
                        st.rerun()
                else:
                    if st.button(
                        f"🔓 Unlock {plan_name}",
                        key=f"card_btn_{plan_name}",
                        type="primary",
                        use_container_width=True,
                    ):
                        st.session_state["upgrade_target_plan"] = plan_name
                        st.rerun()

    st.divider()
    locked_plans = [p for p in PLAN_ORDER if p not in unlocked_plans]

    if not locked_plans:
        st.success("🎉 You have unlocked **Free**, **Aura Plus**, and **Aura Pro**! Use the cards above or the sidebar pills to switch between them anytime.")
    else:
        st.subheader("Unlock a New Plan")
        st.caption(
            "Purchase a locked tier using **UPI**, **Card**, or **COD** (or promo code `AURA100`). Once unlocked, you can switch between your owned plans anytime."
        )

        default_target = st.session_state.get("upgrade_target_plan", locked_plans[0])
        if default_target not in locked_plans:
            default_target = locked_plans[0]

        target_plan = st.selectbox(
            "Select Plan to Unlock",
            locked_plans,
            index=locked_plans.index(default_target),
            key="upgrade_target_plan",
        )

        payment_method = st.radio(
            "Payment Method",
            ["UPI", "Card", "COD"],
            horizontal=True,
        )

        upi_app = None
        upi_id = ""
        card_type = None
        card_last4 = ""

        if payment_method == "UPI":
            u_col1, u_col2 = st.columns(2)
            with u_col1:
                upi_app = st.selectbox("Select UPI App", UPI_APPS, index=0)
            with u_col2:
                upi_id = st.text_input("UPI ID", placeholder="yourname@okaxis / yourname@ybl")
        elif payment_method == "Card":
            c_col1, c_col2 = st.columns(2)
            with c_col1:
                card_type = st.selectbox("Select Card / Bank Type", CARD_TYPES, index=0)
            with c_col2:
                card_last4 = st.text_input("Card Last 4 Digits (Demo)", max_chars=4, placeholder="4242")
        else:
            st.info("💵 **COD Selected:** Cash on Delivery / Offline pass selected (no online card or UPI required).")

        with st.form("upgrade_checkout_form"):
            f_col1, f_col2 = st.columns(2)
            with f_col1:
                holder_name = st.text_input("Subscriber Name", value=data["profile"]["name"])
                billing_email = st.text_input("Billing Email", placeholder="name@example.com")
            with f_col2:
                promo_code = st.text_input("Promo Code (Optional)", placeholder="AURA100")

            submitted_plan = st.form_submit_button(f"Unlock & Activate {target_plan}", type="primary")
            if submitted_plan:
                now_dt = datetime.now()
                price = PLANS[target_plan]["price_inr"]
                discount_note = " (100% Promo Applied)" if promo_code.strip().upper() == "AURA100" and price > 0 else ""

                updated_unlocked = normalize_unlocked_plans(data["subscription"])
                if target_plan not in updated_unlocked:
                    updated_unlocked.append(target_plan)

                data["subscription"]["unlocked_plans"] = [p for p in PLAN_ORDER if p in updated_unlocked]
                data["subscription"]["plan"] = target_plan
                data["subscription"]["billing_cycle"] = "Monthly"
                data["subscription"]["payment_method"] = payment_method

                if payment_method == "UPI":
                    clean_upi = upi_id.strip() or "upi-verified"
                    data["subscription"]["payment_detail"] = f"{upi_app} · {clean_upi}"
                    ref_prefix = "UPI"
                elif payment_method == "Card":
                    clean_digits = "".join(ch for ch in card_last4 if ch.isdigit())[-4:] or "4242"
                    data["subscription"]["payment_detail"] = f"{card_type} · ••••{clean_digits}"
                    ref_prefix = "CARD"
                else:
                    data["subscription"]["payment_detail"] = "COD"
                    ref_prefix = "COD"

                data["subscription"]["renewed_on"] = now_dt.strftime("%b %d, %Y")
                data["subscription"]["next_billing_date"] = (now_dt + timedelta(days=30)).strftime("%b %d, %Y")
                data["subscription"]["last_payment_ref"] = f"{ref_prefix}-{now_dt.strftime('%Y%m%d%H%M')}"

                enforce_plan_and_model(data)
                save_data(data)
                st.success(
                    f"Unlocked and switched to **{target_plan}** (₹{price}/month{discount_note}) via **{payment_method}** for **{holder_name.strip() or 'Subscriber'}**."
                )
                st.rerun()


# --- Main View 5: Settings & Profile ---
else:
    st.header("Settings & Profile")

    tab_profile, tab_model, tab_storage = st.tabs(["👤 Profile", "⚙️ Model & Search", "💾 Chat Data"])

    with tab_profile:
        with st.form("profile_form"):
            name_val = st.text_input("Display Name", value=data["profile"]["name"])
            role_val = st.text_input("Role / Focus", value=data["profile"]["role"])
            instr_val = st.text_area(
                "Custom System Instructions",
                value=data["profile"]["custom_instructions"],
                height=140,
            )
            if st.form_submit_button("Save Profile", type="primary"):
                data["profile"]["name"] = name_val.strip() or "Explorer"
                data["profile"]["role"] = role_val.strip()
                data["profile"]["custom_instructions"] = instr_val.strip()
                save_data(data)
                st.success("Profile saved.")

    with tab_model:
        model_options = get_allowed_models(current_plan)
        current_model = data["settings"]["model"]
        model_idx = model_options.index(current_model) if current_model in model_options else 0

        if current_plan == "Free":
            st.info(
                "Active Plan: **Free** — Free models (`gemini-3.5-flash-lite`, `gemini-3.8-flash`) are available. "
                "Unlock or switch to **Aura Plus** (`gemini-4-hydrogen`) or **Aura Pro** (`gemini-4-carbon`) in **Upgrade**."
            )
        elif current_plan == "Aura Plus":
            st.info(
                "Active Plan: **Aura Plus** — Free + Plus models unlocked (`gemini-4-hydrogen`). "
                "**Aura Pro** models (`gemini-4-carbon`) require **Aura Pro**."
            )
        else:
            st.success("Active Plan: **Aura Pro** — all Free, Plus, and Pro models are available.")

        with st.form("model_form"):
            selected_model = st.selectbox("Gemini Model (Active Plan Only)", model_options, index=model_idx)
            temp_val = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=2.0,
                value=float(data["settings"]["temperature"]),
                step=0.1,
            )
            search_val = st.checkbox(
                "Default to Search Engine Mode",
                value=bool(data["settings"]["use_search"]),
            )
            if st.form_submit_button("Save Settings", type="primary"):
                if selected_model in model_options:
                    data["settings"]["model"] = selected_model
                data["settings"]["temperature"] = temp_val
                data["settings"]["use_search"] = search_val
                save_data(data)
                st.success("Model settings saved.")

    with tab_storage:
        st.write(f"Stored chats in `{DATA_FILE}`: **{len(data['chats'])}**")
        if st.button("Clear All Chats", type="secondary"):
            data["chats"] = []
            new_id = create_new_chat(data)
            st.session_state.active_chat_id = new_id
            save_data(data)
            st.rerun()