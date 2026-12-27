import os
import requests
from duckduckgo_search import DDGS

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"].strip()
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()

MY_PROFILE = """
- Country: India
- ‎Student/Working: College student (b.sc)
‎- Age: 20
- ‎Interests: Essay/Innovation competitions, Creative Writing, Environment Protection, Climate Change, Social Development, Education and Learning, Public Speaking, Leadership Skills, Mathematics, poster making, Space Science, All creative
- ‎Cost preference: Free entry only/ Fully funded preferred
"""

def search_competitions():
    results = []
    queries = [
        "international hackathon for students free",
        "global student competition cash prize",
    ]
    with DDGS() as ddgs:
        for q in queries:
            for r in ddgs.text(q, max_results=5):
                results.append(f"Title: {r['title']}\nLink: {r['href']}\nInfo: {r['body']}\n")
    return "\n---\n".join(results)

def check_eligibility(comp_data):
    prompt = f"""
    Neeche di gayi profile ke hisaab se in international competitions ko check karo.
    Sirf wahi competitions select karo jismein yeh person ELIGIBLE hai (India allowed, free entry, right age/category).
    Har selected competition ka Naam, kyun eligible hai (1 line), aur Link do.
    Agar koi eligible nahi hai, to sirf "NO_MATCH" likho.

    Profile:
    {MY_PROFILE}

    Competitions Data:
    {comp_data}
    """

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    resp = requests.post(url, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    r = requests.post(url, json=payload, timeout=30)
    if not r.ok:
        print("Telegram error:", r.status_code, r.text)

if __name__ == "__main__":
    data = search_competitions()
    analysis = check_eligibility(data)
    if "NO_MATCH" not in analysis:
        send_telegram(f"Aapke liye Naye Eligible Competitions:\n\n{analysis}")
    else:
        print("Aaj koi naya matching competition nahi mila.")

