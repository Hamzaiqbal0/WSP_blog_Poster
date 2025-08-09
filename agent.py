import os
import requests
import schedule
import time
from twilio.rest import Client
from dotenv import load_dotenv

# 🔐 Load environment variables
load_dotenv()

# 📦 Twilio config
TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH = os.getenv("TWILIO_AUTH_TOKEN")
FROM_WHATSAPP = os.getenv("FROM_WHATSAPP")
TO_WHATSAPP = os.getenv("TO_WHATSAPP")

# 🔐 API keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

# 📁 File to store used topics
USED_TOPICS_FILE = "used_topics.txt"

# 📚 Load used topics from file
def load_used_topics():
    if not os.path.exists(USED_TOPICS_FILE):
        return set()
    with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f.readlines())

# 📝 Save a new topic to file
def save_topic(topic):
    with open(USED_TOPICS_FILE, "a", encoding="utf-8") as f:
        f.write(topic.strip() + "\n")

# 📰 Get a new, unused trending topic
def get_trending_topic():
    url = f"https://newsapi.org/v2/top-headlines?category=technology&language=en&pageSize=10&apiKey={NEWSAPI_KEY}"
    response = requests.get(url)
    articles = response.json().get("articles", [])
    used_topics = load_used_topics()

    for article in articles:
        title = article.get("title", "").strip()
        if title and title not in used_topics:
            save_topic(title)
            return title

    return "A new trending tech topic (no unused topics found)"

# 🧠 Generate blog using OpenRouter based on topic
def generate_blog():
    trending_topic = get_trending_topic()
    prompt = f"Write a short, 50-word blog on this trending technology topic: {trending_topic}"
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "mistralai/mistral-7b-instruct:free",
        "messages": [
            {"role": "system", "content": "You are a helpful and creative blog writer."},
            {"role": "user", "content": prompt}
        ]
    }

    res = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data)
    blog = res.json()['choices'][0]['message']['content']
    return f"🔸Topic: {trending_topic}\n\n{blog}"

# 📤 Send blog to WhatsApp via Twilio
def send_whatsapp_message(message):
    client = Client(TWILIO_SID, TWILIO_AUTH)
    client.messages.create(
        body=message,
        from_=FROM_WHATSAPP,
        to=TO_WHATSAPP
    )

# 🚀 Agent logic
def daily_blog_agent():
    print("🔁 Running agent...")
    blog = generate_blog()
    send_whatsapp_message(f"📝 Your Daily Blog:\n\n{blog}")
    print("✅ Blog sent via WhatsApp.")

# 🕓 Schedule the job daily at 10:00 AM (customizable)
schedule.every().day.at("10:00").do(daily_blog_agent)

# Manual run once (for testing)
if __name__ == "__main__":
    daily_blog_agent()
    print("⌛ Waiting for next schedule (if running long)...")
    while True:
        schedule.run_pending()
        time.sleep(60)
