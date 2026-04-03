from ollama import Client
import re
import os
from datetime import datetime
import json
from django.utils import timezone

OLLAMA_API_KEY = os.environ.get("OLLAMA_API_KEY")

def process_goalsheet_text(raw_text: str) -> str:
    """
    Processes the user's goalsheet text using Ollama Cloud API
    and returns structured text with Values, Visions, and Habits/Intentions.
    """
    if not raw_text.strip():
        return "Error: Empty text received for processing."

    system_prompt = """
    You are a Goal Structuring Assistant.
    Read the user's text and categorize it into these sections:

    1. Values — core guiding principles (e.g., peace, growth, freedom)
    2. Visions — where they see themselves, their aspirations
    3. Habits or Intentions — daily actions or routines that reflect those visions

    Format the output exactly as below:

    Values:
    - value1
    - value2

    Visions:
    - vision1
    - vision2

    Habits or Intentions:
    - habit1
    - habit2
    """

    try:
        client = Client(
            host="https://ollama.com",
            headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
        )

        messages = [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": raw_text.strip()}
        ]

        response_text = ""
        for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
            response_text += part.get("message", {}).get("content", "")

        structured_output = response_text.strip()

        if not structured_output or "Values:" not in structured_output:
            print("⚠️ Invalid or incomplete structured output.")
            return None

        return structured_output

    except Exception as e:
        print(f"⚠️ Ollama Cloud processing failed: {e}")
        return None


def rephrase_text_with_ollama(raw_text: str) -> str:
    """
    Rephrases journal text into a smooth, coherent entry using Ollama Cloud.
    """
    if not raw_text.strip():
        return "Error: Empty text received for rephrasing."

    system_prompt = """
    You are a Journal Rewriter.
    Take messy or fragmented journal notes and rewrite them into
    smooth, emotionally aware, coherent entries — while preserving tone and meaning.
    """

    try:
        client = Client(
            host="https://ollama.com",
            headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
        )

        messages = [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": raw_text.strip()}
        ]

        response_text = ""
        for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
            response_text += part.get("message", {}).get("content", "")

        return response_text.strip() or None

    except Exception as e:
        print(f"⚠️ Ollama Cloud rephrase failed: {e}")
        return None


def analyze_goalsheet_for_books(goalsheet_text: str):
    """
    Analyzes user's goalsheet and recommends relevant books.
    """
    if not goalsheet_text.strip():
        return None

    system_prompt = """
    You are a Literary Recommendation Assistant.
    Analyze the user's goals, values, and visions, then recommend
    up to 10 books that align with their aspirations or mindset.

    For each book, format as:

    1. <Book Title>
       - Key Point 1
       - Key Point 2
       - Key Point 3
    """

    try:
        client = Client(
            host="https://ollama.com",
            headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
        )

        messages = [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": goalsheet_text.strip()}
        ]

        response_text = ""
        for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
            response_text += part["message"]["content"]

        return response_text.strip()

    except Exception as e:
        print(f"⚠️ Ollama Cloud processing failed: {e}")
        return None


def generate_books_from_goalsheet(goalsheet_text: str):
    """
    Uses the analyze_goalsheet_for_books() LLM function to generate
    structured book recommendations and returns clean JSON (max 4).
    """

    if not goalsheet_text or not goalsheet_text.strip():
        print("⚠️ Empty goalsheet text received.")
        return None

    try:
        # 🔮 Call the LLM
        ai_output = analyze_goalsheet_for_books(goalsheet_text)
        if not ai_output:
            print("⚠️ No AI output received.")
            return None

        # ✅ Extract clean titles from numbered list (e.g. "1. The Power of Now – Eckhart Tolle")
        pattern = r"^\s*\d+\.\s*\**([^*\n]+)\**"
        matches = re.findall(pattern, ai_output, flags=re.MULTILINE)

        # Fallback for non-numbered, capitalized lines
        if not matches:
            alt_lines = [
                line.strip(" -*•\t") for line in ai_output.splitlines()
                if len(line.strip()) > 3 and line[0].isupper()
            ]
            matches = alt_lines

        # ✅ Clean & limit to 4 books
        books = []
        for title in matches[:4]:
            clean_title = re.sub(r"[*_#<>~`]+", "", title).strip()
            if clean_title and not clean_title.lower().startswith(
                ("book", "here are", "recommended", "suggested")
            ):
                books.append({"title": clean_title})

        return books if books else None

    except Exception as e:
        print(f"⚠️ Error generating books from goalsheet: {e}")
        return None
    

def generate_book_takeaways(book_title: str):
    """
    Calls the LLM to generate 10 key takeaways or insights for a given book.
    """
    if not book_title.strip():
        return None

    system_prompt = f"""
    You are a Book Insight Summarizer.
    For the book titled "{book_title}", provide exactly 10 concise and meaningful
    takeaways or lessons that reflect its essence, philosophy, or guidance.

    Format as a clean bullet list:
    - takeaway 1
    - takeaway 2
    ...
    - takeaway 10
    """

    try:
        client = Client(
            host="https://ollama.com",
            headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
        )

        messages = [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": f"Give 10 best takeaways from '{book_title}'."}
        ]

        response_text = ""
        for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
            response_text += part.get("message", {}).get("content", "")

        # Extract bullet points
        takeaways = [
            line.strip(" -*•\t") for line in response_text.splitlines()
            if line.strip() and (line.startswith("-") or line[0].isdigit())
        ]

        # Limit to 10
        return takeaways[:10]

    except Exception as e:
        print(f"⚠️ LLM book takeaways failed: {e}")
        return None






#-----------------------------------
#SAFE JSON EXTRACTION
#-----------------------------------

def extract_json(text):
    match = re.search(r"{.*}", text, re.DOTALL)

    if match:
        return json.loads(match.group())

    raise ValueError("Valid JSON not found in LLM response")

#-----------------------------------
#JOURNAL ANALYSIS
#-----------------------------------

def analyze_journal_entry(journal_text: str):

    system_prompt = """
You are a behavioral journal analysis AI.

You MUST return ONLY valid JSON.

STRICT RULES:
- No explanation
- No markdown
- No text outside JSON
- Ensure valid JSON format
- Fill all fields

Schema:

{
  "emotion": "string",
  "emotion_tags": ["string"],
  "energy_level": "string",
  "topics": ["string"],
  "behavior_tags": ["string"],
  "social_interaction": "string",
  "significant_events": ["string"],
  "goal_mentions": ["string"],
  "reflection_detected": true,
  "reflection_note": "string",
  "word_count": 0
}
"""

    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {"role": "user", "content": journal_text}
    ]

    response_text = ""
    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    # =========================================
    # 🔥 FUNCTION-CALLING STYLE JSON EXTRACTION
    # =========================================
    def extract_json_safe(text):
        try:
            # Try direct parse
            return json.loads(text)
        except:
            pass

        # Try extracting JSON block using regex
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass

        return None

    parsed = extract_json_safe(response_text)

    # =========================================
    # 🔥 FALLBACK (NEVER BREAK PIPELINE)
    # =========================================
    if not parsed:
        print("⚠️ Invalid JSON from LLM → using fallback")

        parsed = {
            "emotion": "unknown",
            "emotion_tags": [],
            "energy_level": "unknown",
            "topics": [],
            "behavior_tags": [],
            "social_interaction": "unknown",
            "significant_events": [],
            "goal_mentions": [],
            "reflection_detected": False,
            "reflection_note": "",
            "word_count": len(journal_text.split())
        }

    # =========================================
    # 🔥 SCHEMA NORMALIZATION (STRICT)
    # =========================================
    def ensure_list(val):
        return val if isinstance(val, list) else []

    def ensure_str(val):
        return str(val) if val is not None else ""

    parsed = {
        "emotion": ensure_str(parsed.get("emotion")),
        "emotion_tags": ensure_list(parsed.get("emotion_tags")),
        "energy_level": ensure_str(parsed.get("energy_level")),
        "topics": ensure_list(parsed.get("topics")),
        "behavior_tags": ensure_list(parsed.get("behavior_tags")),
        "social_interaction": ensure_str(parsed.get("social_interaction")),
        "significant_events": ensure_list(parsed.get("significant_events")),
        "goal_mentions": ensure_list(parsed.get("goal_mentions")),
        "reflection_detected": bool(parsed.get("reflection_detected")),
        "reflection_note": ensure_str(parsed.get("reflection_note")),
        "word_count": int(parsed.get("word_count", len(journal_text.split())))
    }

    return parsed
#-----------------------------------
#DAILY REPORT
#-----------------------------------

def generate_daily_report(journal_text: str, analysis_json: dict):

    system_prompt = """

    You are a reflective journaling assistant.

    Write a short daily reflection report.

    Include:

    Emotional tone

    Key insights

    Behavioral observations

    Reflection summary
    """

    client = Client(
    host="https://ollama.com",
    headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    messages = [
    {"role": "system", "content": system_prompt.strip()},
    {
    "role": "user",
    "content": f"""
    Journal:
    {journal_text}

    Analysis:
    {json.dumps(analysis_json, indent=2)}
    """
    }
    ]

    response_text = ""
    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text.strip()
# -----------------------------------
#WEEKLY REPORT
# -----------------------------------

def generate_weekly_report(week_entries, goalsheet, personal_info, missing_dates=None):

    system_prompt = """

    You are a supportive life reflection AI.

    Your goal is to help the user improve consistency and self-awareness.

    Rules:
    - Never be judgmental
    - Encourage small, sustainable habits
    - Acknowledge missing days gently
    - Focus on growth, not perfection

    Generate a structured weekly reflection.

    """

    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {
            "role": "user",
            "content": f"""

    Weekly Entries:
    {json.dumps(week_entries, indent=2)}

    Missing Days (explicitly provided by system):
    {missing_dates if missing_dates else "No missing days"}

    Instructions:
    - You MUST use the "Missing Days" list above
    - Do NOT infer missing days from entries alone
    - Explicitly mention missing days
    - Encourage consistency gently
    - If no entries exist, generate a motivational reflection
    """

    }
    ]

    response_text = ""
    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text.strip()
# -----------------------------------
#FILE STORAGE HELPERS (IMPORTANT)
# -----------------------------------

# -----------------------------------
# FILE STORAGE HELPERS (IMPORTANT)
# -----------------------------------

BASE_REPORT_PATH = "media/reports"


def save_daily_report(user_id, date_str, report_text):
    path = os.path.join(BASE_REPORT_PATH, str(user_id), "daily")
    os.makedirs(path, exist_ok=True)

    file_path = os.path.join(path, f"{date_str}.txt")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    return file_path


def update_weekly_json(user_id, entry_data, weekly_json_dir):
    import os
    import json
    from datetime import datetime, timedelta
    from django.utils import timezone

    # =========================================
    # 🔥 USE PASSED DIRECTORY (NOT ROOT)
    # =========================================
    os.makedirs(weekly_json_dir, exist_ok=True)

    # =========================================
    # 🧠 CORRECT WEEK CALCULATION
    # =========================================
    entry_date = datetime.strptime(entry_data["date"], "%Y-%m-%d").date()
    week_start = entry_date - timedelta(days=entry_date.weekday())

    week_id = week_start.strftime("%Y-W%W")

    # =========================================
    # 📁 FILE PATH (MONTH/weekly)
    # =========================================
    file_path = os.path.join(weekly_json_dir, f"{week_id}.json")

    # =========================================
    # 📥 LOAD OR INIT
    # =========================================
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            week_data = json.load(f)
    else:
        week_data = {"entries": []}

    # =========================================
    # 🔄 UPSERT ENTRY
    # =========================================
    updated = False
    for i, entry in enumerate(week_data["entries"]):
        if entry["date"] == entry_data["date"]:
            week_data["entries"][i] = entry_data
            updated = True
            break

    if not updated:
        week_data["entries"].append(entry_data)

    # =========================================
    # 💾 SAVE
    # =========================================
    with open(file_path, "w") as f:
        json.dump(week_data, f, indent=2)

    return week_data


def update_monthly_json(user_id, weekly_entry):
    import os, json
    from datetime import datetime

    path = os.path.join(BASE_REPORT_PATH, str(user_id), "monthly")
    os.makedirs(path, exist_ok=True)

    today = timezone.localtime()
    month_id = today.strftime("%Y-%m")  # 2026-03

    file_path = os.path.join(path, f"{month_id}.json")

    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            month_data = json.load(f)
    else:
        month_data = {"entries": []}

    # replace if same week exists
    updated = False
    for i, entry in enumerate(month_data["entries"]):
        if entry["week"] == weekly_entry["week"]:
            month_data["entries"][i] = weekly_entry
            updated = True
            break

    if not updated:
        month_data["entries"].append(weekly_entry)

    with open(file_path, "w") as f:
        json.dump(month_data, f, indent=2)

    return month_data


def generate_monthly_report(weekly_entries, goals, user_info, history=None):

    system_prompt = """
    You are a life reflection AI.

    You analyze behavioral patterns over time.

    Context:
    - Weekly summaries are the primary signal
    - Additional user background (goals + lifestyle) is provided as hidden context

    STRICT RULES:
    - Do NOT explicitly mention goals, personal info, or user profile
    - Do NOT reference background data directly
    - Use it only to enhance interpretation and depth

    Your task:
    1. Identify overall emotional trends
    2. Analyze behavioral consistency
    3. Detect growth or regression patterns
    4. Highlight meaningful improvements
    5. Point out areas needing attention

    Output should feel natural, reflective, and observational.
    """

    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {
            "role": "user",
            "content": f"""
    Background Context (hidden, do not reference directly):
    {{
        "personal_info": {json.dumps(user_info)},
        "goals": {json.dumps(goals)},
        "profile_changes": {json.dumps(history)}
    }}

    Weekly Summaries:
    {json.dumps(weekly_entries, indent=2)}

    Instructions:
    - The "Background Context" is strictly for internal reasoning
    - NEVER mention or reference it explicitly in any form
    - Do NOT say phrases like "based on your goals", "your profile shows", or "you changed"
    - Do NOT reveal that background data exists

    - Use background context silently to:
        • detect shifts in behavior or mindset
        • identify changes in patterns over time
        • understand inconsistencies between intention and action

    - Focus only on natural, experience-based observations
    - Make insights feel inferred, not data-driven
    - Highlight meaningful patterns, transitions, and trends

    Output should feel reflective, human, and perceptive.
    """
        }
    ]

    response_text = ""
    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text.strip()