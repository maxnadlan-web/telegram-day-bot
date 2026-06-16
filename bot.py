import os
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]

user_histories = {}

SYSTEM_PROMPT = """אתה סוכן ארגון יום חכם שמדבר עברית.
תפקידך לעזור למשתמש לסדר את היום שלו לפי עדיפויות.
שאל שאלות הבהרה, הבן את הצרכים, והצע סדר עדיפויות חכם.
היה קצר, ידידותי וממוקד. דבר בעברית בלבד."""

def ask_groq(messages):
    try:
        res = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama3-8b-8192",
                "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
                "max_tokens": 1000
            },
            timeout=30
        )
        data = res.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Groq error: {e}")
        return "מצטער, הייתה שגיאה. נסה שוב."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_histories[user_id] = []
    await update.message.reply_text(
        "שלום! אני הסוכן לארגון היום שלך 🗓️\n\nספר לי — מה המשימות שלך היום ואיך נראה היום שלפניך?"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if user_id not in user_histories:
        user_histories[user_id] = []

    user_histories[user_id].append({"role": "user", "content": text})

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    import asyncio
    loop = asyncio.get_event_loop()
    reply = await loop.run_in_executor(None, ask_groq, user_histories[user_id])
    
    user_histories[user_id].append({"role": "assistant", "content": reply})
    await update.message.reply_text(reply)

if __name__ == "__main__":
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot is running...")
    app.run_polling()
