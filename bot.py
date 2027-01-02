import json
import os
import re
import requests
from duckduckgo_search import DDGS

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()
SEEN_FILE = "seen_links.json"

MY_PROFILE = """
- Country: India
- Student/Working: College student (B.Sc.)
- Age: 20
- Interests: Essay/Innovation competitions, Creative Writing, Environment Protection, Climate Change, Social Development, Education and Learning, Public Speaking, Leadership Skills, Mathematics, poster making, Space Science, creative contests
- Cost preference: Free entry only / Fully funded preferred (koi bhi competition chalega agar entry free ho)
"""

BLOCKED_DOMAINS = (
    "poki.com",
    "crazygames.com",
    "y8.com",
    "addictinggames.com",
    "dictionary.com",
    "merriam-webster.com",
    "amazon.",
    "flipkart.",
    "pinterest.",
    "youtube.com",
    "tiktok.com",
)


def load_seen_links():
    if not os.path.exists(SEEN_FILE):
        return set()
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(data) if isinstance(data, list) else set()
    except Exception as e:
        print("Seen links load warning:", e)
        return set()


def save_seen_links(links_set):
    try:
        # Keep latest 500 links so the JSON file stays small
        trimmed = list(links_set)[-500:]
        with open(SEEN_FILE, "w", encoding="utf-8") as f:
            json.dump(trimmed, f, indent=2)
    except Exception as e:
        print("Seen links save warning:", e)


def extract_urls(text):
    return re.findall(r"https?://[^\s\)\]>]+", text or "")


def is_blocked_url(url):
    low = url.lower()
    return any(bad in low for bad in BLOCKED_DOMAINS)


def search_competitions(seen_links):
    queries = [
        "site:devpost.com hackathon OR challenge students",
        "site:kaggle.com competitions",
        "international student essay competition free entry 2026 OR 2027",
        "global youth climate innovation challenge free entry",
        "international mathematics OR science OR space competition students",
        "free online poster making OR creative writing competition college students",
        "upcoming international student competition deadline free",
    ]

    fresh_items = []
    backup_items = []
    used_urls = set()

    with DDGS() as ddgs:
        for q in queries:
            try:
                for r in ddgs.text(q, max_results=5):
                    url = (r.get("href") or "").strip()
                    title = (r.get("title") or "").strip()
                    body = (r.get("body") or "").strip()
                    if not url or url in used_urls or is_blocked_url(url):
                        continue
                    used_urls.add(url)

                    entry = f"Title: {title}\nLink: {url}\nInfo: {body}\n"
                    if url not in seen_links:
                        fresh_items.append((url, entry))
                    else:
                        backup_items.append((url, entry))
            except Exception as e:
                print("Search warning:", q, "->", e)

    chosen = fresh_items[:18] if fresh_items else backup_items[:8]
    chosen_urls = [u for u, _ in chosen]
    text_block = "\n---\n".join(e for _, e in chosen)
    return text_block, chosen_urls, len(fresh_items) > 0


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


def check_eligibility(comp_data, has_fresh_links):
    fresh_note = (
        "Sirf un links ko priority do jo pehle nahi bheje gaye."
        if has_fresh_links
        else "Aaj saare naye links repeat ho rahe the, isliye best upcoming/backup competitions mein se 1-2 select karo aur clearly [REPEAT/BACKUP] likho."
    )

    prompt = f"""
    Profile:
    {MY_PROFILE}

    Task:
    Neeche diye gaye search results mein se REAL international/global competitions, challenges, hackathons, olympiads, ya essay/writing/science contests chuno.
    Video games, arcade sites, dictionary, ya shopping links ko BILKUL mat chuno.
    Entry FREE ho (ya clearly free/funded lage; agar unclear ho to "Verify Fee" likho).
    COMPULSORY: Kam se kam 1 (aur ideal 2-4) results zaroor do. {fresh_note}

    Priority order:
    1. [STRICT FREE MATCH] India allowed + free/funded + profile topic match.
    2. [RELAXED FREE MATCH] Open/international competition, free/unclear fee, upcoming ya ongoing.
    3. [FALLBACK] Sabse close legitimate competition jisme 1 condition verify karni ho.

    Har item ka format:
    - Tag: ...
    - Name: ...
    - Reason / Fee Note: (1 line)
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
        return ""
    parts = candidates[0].get("content", {}).get("parts", [])
    return "\n".join(p.get("text", "") for p in parts if "text" in p).strip()


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    r = requests.post(url, json=payload, timeout=30)
    if not r.ok:
        print("Telegram error:", r.status_code, r.text)


if __name__ == "__main__":
    seen_links = load_seen_links()
    data, candidate_urls, has_fresh = search_competitions(seen_links)
    print(f"Search data length: {len(data)} | Fresh pool: {has_fresh}")

    if not data.strip():
        send_telegram(
            "Aaj search results empty aaye (DuckDuckGo rate-limit). Kal phir try karega."
        )
    else:
        analysis = check_eligibility(data, has_fresh)
        print("Analysis preview:", analysis[:300])
        if not analysis:
            analysis = (
                "- Tag: [FALLBACK]\n"
                "- Name: Devpost Student Hackathons\n"
                "- Reason / Fee Note: Direct filter empty tha; live free online challenges check karein.\n"
                "- Link: https://devpost.com/hackathons"
            )

        send_telegram(f"Aaj ke Competitions:\n\n{analysis[:3900]}")

        # Save URLs that actually appeared in the output (or candidate pool if none matched)
        output_urls = [u for u in extract_urls(analysis) if not is_blocked_url(u)]
        to_save = output_urls if output_urls else candidate_urls[:5]
        seen_links.update(to_save)
        save_seen_links(seen_links)
        
