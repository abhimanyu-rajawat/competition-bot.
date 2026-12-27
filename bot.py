import os
import requests
from duckduckgo_search import DDGS
import google.generativeai as genai

# Environment variables (GitHub Secrets se aayenge)
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# Yahan apni details change kar lena
MY_PROFILE = """
- Country: India
- Student/Working: College student (b.sc)
- Age: 20
- Interests: Essay/Innovation competitions, Creative Writing, Environment Protection, Climate Change, Social Development, Education and Learning, Public Speaking, Leadership Skills, Mathematics, poster making, Space Science, All creative
- Cost preference: Free entry only/ Fully funded preferred
"""

def search_competitions():
    results = []
    queries = [
        "international hackathon for students 2026 free",
        "global student competition 2026 cash prize",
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
    response = model.generate_content(prompt)
    return response.text

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}
    requests.post(url, json=payload)

if __name__ == "__main__":
    data = search_competitions()
    analysis = check_eligibility(data)
    if "NO_MATCH" not in analysis:
        send_telegram(f"🚀 *Aapke liye Naye Eligible Competitions:*\n\n{analysis}")
    else:
        print("Aaj koi naya matching competition nahi mila.")
      
