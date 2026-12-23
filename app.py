import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from google import genai

app = Flask(__name__)

# Put your real key inside quotes below, OR set GEMINI_API_KEY in PyCharm Run Config
API_KEY = (
    os.environ.get("GEMINI_API_KEY")
    or "AIzaSyYOUR_ACTUAL_KEY_HERE"
).strip()

# Reject empty values or obvious placeholders
API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
client = genai.Client(api_key=API_KEY)



saathi_state = {
    "message": "Namaste! I am Saathi. How are you feeling today?",
    "time": datetime.now().strftime("%I:%M %p"),
    "is_reminder": False,
    "is_error": False,
}


def trigger_reminder(title: str, note: str) -> None:
    saathi_state["message"] = f"⏰ {title}: {note}"
    saathi_state["time"] = datetime.now().strftime("%I:%M %p")
    saathi_state["is_reminder"] = True
    saathi_state["is_error"] = False


scheduler = BackgroundScheduler()
scheduler.add_job(
    trigger_reminder,
    "cron",
    hour=9,
    minute=0,
    args=["Morning Medicine", "Please take your morning tablet with a full glass of water."],
)
scheduler.add_job(
    trigger_reminder,
    "cron",
    hour=14,
    minute=0,
    args=["Afternoon Medicine", "Please have lunch first, then take your afternoon dose."],
)
scheduler.start()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/status")
def status():
    return jsonify(saathi_state)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_text = (data.get("message") or "").strip()

    if not user_text:
        return jsonify({
            "reply": "Please type a message so I can reply.",
            "time": datetime.now().strftime("%I:%M %p"),
            "is_error": False,
        })

    if not client:
        msg = "Server is running, but no valid Gemini API key was found."
        saathi_state.update({
            "message": msg,
            "time": datetime.now().strftime("%I:%M %p"),
            "is_reminder": False,
            "is_error": True,
        })
        return jsonify({"reply": msg, "time": saathi_state["time"], "is_error": True})

    prompt = (
        "You are Saathi, a warm, gentle, patient AI companion for elderly people. "
        "Keep answers short (2 to 3 simple, comforting sentences).\n"
        f"Elderly user said: {user_text}"
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        reply = (response.text or "I am right here with you.").strip()
        is_error = False
    except Exception as exc:
        print(f"[SAATHI GEMINI ERROR]: {exc}")
        reply = f"Gemini error: {exc}"
        is_error = True

    now_str = datetime.now().strftime("%I:%M %p")
    saathi_state.update({
        "message": reply,
        "time": now_str,
        "is_reminder": False,
        "is_error": is_error,
    })
    return jsonify({"reply": reply, "time": now_str, "is_error": is_error})


@app.route("/test-reminder", methods=["POST"])
def test_reminder():
    trigger_reminder("Medicine Alert", "Please take your scheduled tablet with a glass of water.")
    return jsonify(saathi_state)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=True, use_reloader=False)





