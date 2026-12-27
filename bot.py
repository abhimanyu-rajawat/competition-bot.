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

def pick_model():
    candidates = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash-latest",
    ]
    list_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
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
    Neeche di gayi profile ke hisaab se in international competitions ko check karo.
    Sirf wahi competitions select karo jismein yeh person ELIGIBLE hai (India allowed, free entry, right age/category).
    Har selected competition ka Naam, kyun eligible hai (1 line), aur Link do.
    Agar koi eligible nahi hai, to sirf "NO_MATCH" likho.

    Profile:
    {MY_PROFILE}

    Competitions Data:
    {comp_data}
    """

    model_name = pick_model()
    print("Using model:", model_name)
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_name}:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    resp = requests.post(url, json=payload, timeout=60)
    if not resp.ok:
        print("Gemini error response:", resp.status_code, resp.text)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]
    
    if __name__ == "__main__":
      data = search_competitions()
      print("Search data length:", len(data))
      if not data.strip():
        send_telegram("Warning: Search results empty aaye. Queries ya search source check karein.")
      else:
          analysis = check_eligibility(data)
          print("Analysis preview:", analysis[:300])
          if "NO_MATCH" not in analysis:
              send_telegram(f"Aapke liye Naye Eligible Competitions:\n\n{analysis}")
          else:
              print("Aaj koi naya matching competition nahi mila.")
            
