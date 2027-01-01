import os
import requests
from duckduckgo_search import DDGS

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()

MY_PROFILE = """
- Country: India
- Student/Working: College student (B.Sc.)
- Age: 20
- Interests: Essay/Innovation competitions, Creative Writing, Environment Protection, Climate Change, Social Development, Education and Learning, Public Speaking, Leadership Skills, Mathematics, poster making, Space Science, creative contests
- Cost preference: Free entry only / Fully funded preferred
"""


def search_competitions():
    results = []
    queries = [
        "international essay competition students free entry",
        "global student innovation challenge environment climate",
        "international science math competition college students",
        "free online poster making creative writing contest students",
        "international hackathon student free",
    ]
    with DDGS() as ddgs:
        for q in queries:
            try:
                for r in ddgs.text(q, max_results=4):
                    results.append(
                        f"Title: {r.get('title', '')}\n"
                        f"Link: {r.get('href', '')}\n"
                        f"Info: {r.get('body', '')}\n"
                    )
            except Exception as e:
                print("Search warning:", q, "->", e)
    return "\n---\n".join(results)


def pick_model():
    candidates = [
        "gemini-3.5-flash-lite",
        "gemini-3-flash",
        "gemini-2.0-flash",
    ]
    list_url = (
        "https://generativelanguage.googleapis.com/v1beta/models"
        f"?key={GEMINI_API_KEY}"
    )
    try:
        r = requests.get(list_url, timeout=30)
        if r.ok:
            models = r.json().get("models", [])
            supported = []
            for m in models:
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods:
                    supported.append(name)
            for c in candidates:
                if c in supported:
                    return c
            if supported:
                return supported[0]
    except Exception as e:
        print("Model list warning:", e)
    return candidates[0]


def check_eligibility(comp_data):
    prompt = f"""
    Neeche di gayi profile ke hisaab se competitions/challenges select karo:
    {MY_PROFILE}

    GOAL: Roz kam se kam 2-3 useful results zaroor bhejo. "NO_MATCH" mat likho jab tak data bilkul khaali ya bekaar na ho.

    Priority Rules (upar se neeche try karo):
    1. [STRICT MATCH] India allowed, free/funded entry, aur profile ke topics (essay, innovation, creative writing, environment, climate, social development, education, speaking, leadership, math, poster, space science) se match.
    2. [RELAXED MATCH] Agar strict match na mile, to student/open-to-all contests ya jinki fee/country snippet mein unclear ho unhe "Verify Eligibility" ke saath include karo.
    3. [FALLBACK] Agar upar dono na milein, to top 2-3 sabse relevant opportunities pick karo aur clearly likho ki konsi condition compromise hui hai.

    Output Format (har item ke liye):
    - Tag: [STRICT MATCH] / [RELAXED MATCH] / [FALLBACK]
    - Name: ...
    - Why / Compromised condition: (1 line)
    - Link: ...

    Data:
    {comp_data[:12000]}
    """

    model_name = pick_model()
    print("Using model:", model_name)
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_name}:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    resp = requests.post(url, json=payload, timeout=60)
    if not resp.ok:
        print("Gemini error response:", resp.status_code, resp.text)
    resp.raise_for_status()
    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        return "NO_MATCH: Empty response from Gemini."
    parts = candidates[0].get("content", {}).get("parts", [])
    return "\n".join(p.get("text", "") for p in parts if "text" in p).strip()


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    r = requests.post(url, json=payload, timeout=30)
    if not r.ok:
        print("Telegram error:", r.status_code, r.text)


if __name__ == "__main__":
    data = search_competitions()
    print("Search data length:", len(data))
    if not data.strip():
        send_telegram(
            "Aaj search results empty aaye (shayad DuckDuckGo rate-limit). Kal phir try karega."
        )
    else:
        analysis = check_eligibility(data)
        print("Analysis preview:", analysis[:300])
        send_telegram(f"Aaj ke Competitions:\n\n{analysis[:3900]}")
        
