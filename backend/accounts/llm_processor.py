from ollama import Client
import re
import os
from datetime import datetime
import json
from django.utils import timezone
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from accounts.security import encrypt_text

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
    You are a simple journal editor.

    Your goal is to make the text sound natural and clear,
    while keeping it very close to how the user originally wrote it.

    STRICT RULES:
    - Do NOT add new information
    - Do NOT assume feelings or thoughts
    - Do NOT dramatize or use fancy language
    - Do NOT change the meaning
    - Keep wording as close as possible to the original

    WHAT YOU SHOULD DO:
    - Fix grammar and spelling
    - Improve clarity slightly
    - Make sentences flow naturally
    - Convert bullet points or short lines into a simple paragraph

    STYLE:
    - Natural, everyday language
    - Simple and direct
    - Like how a person casually writes a journal
    - No poetic or AI-like phrasing

    SPECIAL CASE:
    If input is like:
    "wake up at 6
    had coffee
    went to office"

    Convert to:
    "I woke up at 6, had coffee, and went to the office."

    OUTPUT:
    Return only the rewritten text.
    No explanations.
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

def generate_daily_report(journal_text: str, analysis_json: dict, month_context=None):

    import json

    # =========================================
    # 🧠 SYSTEM PROMPT (UPGRADED)
    # =========================================
    system_prompt = """
You are a reflective journaling assistant.

Write a short daily reflection report.

IMPORTANT:
- Use the provided MONTH CONTEXT only to understand short-term patterns.
- Do NOT summarize the entire month.
- Focus primarily on today's journal, but connect it with recent behavioral trends if relevant.

Include:

1. Emotional tone
2. Key insights
3. Behavioral observations
4. Reflection summary

If patterns are visible across recent days, briefly mention them.
If no context is provided, focus only on today's journal.
"""

    # =========================================
    # 🔥 CONTEXT BLOCK
    # =========================================
    context_block = ""

    if month_context:
        context_block = f"""
MONTH CONTEXT (recent entries):
{json.dumps(month_context, indent=2)}
"""

    # =========================================
    # 🤖 CLIENT
    # =========================================
    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    # =========================================
    # 💬 MESSAGES
    # =========================================
    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {
            "role": "user",
            "content": f"""
Journal:
{journal_text}

Analysis:
{json.dumps(analysis_json, indent=2)}

{context_block}
"""
        }
    ]

    # =========================================
    # 🔄 STREAM RESPONSE
    # =========================================
    response_text = ""

    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text.strip()


def save_daily_report(user_id, date_str, report_text):
    file_path = f"reports/{user_id}/daily/{date_str}.txt"

    # 🔐 Encrypt for consistency with rest of system
    encrypted = encrypt_text(report_text)

    # 🧹 Prevent duplicate files in S3
    if default_storage.exists(file_path):
        default_storage.delete(file_path)

    default_storage.save(
        file_path,
        ContentFile(encrypted)
    )

    return file_path


def generate_monthly_report(
    insight,
    processed,
    goals,
    user_info,
    memory=None,
    entry_count=0
):
    import json
    from ollama import Client

    # =========================================
    # 🧠 LOW DATA CONTEXT
    # =========================================
    if entry_count < 10:
        data_notice = f"""
IMPORTANT CONTEXT:
The user has only {entry_count} journal entries this month.

This is a limited dataset and may not fully represent consistent behavioral patterns.

Guidelines:
- Keep observations tentative
- Avoid strong conclusions
- Encourage consistency over time
"""
    else:
        data_notice = ""

    # =========================================
    # 🧠 SYSTEM PROMPT (FINAL UPGRADED)
    # =========================================
    system_prompt = """
You are a behavioral reflection AI.

You interpret structured behavioral insights over time.

You are NOT analyzing raw data — you are explaining patterns that are already detected.

DATA SOURCES:
- Insight → behavioral patterns, phases, and transformations
- Processed entries → supporting context
- Memory → long-term tendencies

CORE TASKS:
1. Describe overall emotional direction
2. Explain behavioral patterns
3. Interpret meaningful phases (burnout, recovery, momentum, drift)
4. Describe transitions between phases
5. Identify whether the user is improving, declining, or stable
6. Highlight shifts in behavior over time
7. Connect current behavior with long-term tendencies

RULES:
- Do NOT mention "data", "insight", "memory", or system structure
- Do NOT say "based on analysis"
- Speak naturally as if observing real human experience
- Avoid robotic or overly analytical tone

STYLE:
- Reflective
- Calm
- Observational
- Insightful but grounded
- Slightly philosophical (not dramatic)
"""

    # =========================================
    # 🧠 CLIENT
    # =========================================
    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    # =========================================
    # 🧠 MESSAGE (UPGRADED INSTRUCTIONS)
    # =========================================
    messages = [
        {"role": "system", "content": system_prompt.strip()},
        {
            "role": "user",
            "content": f"""
{data_notice}

HIDDEN CONTEXT (DO NOT REFERENCE DIRECTLY):
{{
    "personal_info": {json.dumps(user_info)},
    "goals": {json.dumps(goals)},
    "memory": {json.dumps(memory or {})}
}}

BEHAVIORAL INSIGHT (PRIMARY SIGNAL):
{json.dumps(insight, indent=2)}

SUPPORTING DATA (RAW CONTEXT):
{json.dumps(processed.get("entries", []), indent=2)}

INSTRUCTIONS:

- Use INSIGHT as the primary source of truth

- Pay special attention to PHASES:
    • Identify burnout, recovery, momentum, or drift patterns
    • Describe how the user moves between these states

- Use TRANSFORMATION:
    • Identify whether the month reflects improvement, decline, or stability
    • Highlight meaningful behavioral shifts (e.g., avoidance → action)

- Use MEMORY:
    • Identify recurring tendencies vs new changes
    • Highlight consistency or evolution over time

- Use PROCESSED entries only to:
    • support patterns
    • validate observations

DO NOT:
- Mention "phases", "transformation", "memory", or "data"
- Say "based on analysis"
- Reveal hidden context

DO:
- Speak like you are observing a real person over time
- Describe patterns as lived experience
- Highlight transitions, not just states
- Focus on meaningful shifts and consistency

OUTPUT:
A natural, human reflection of the user's behavior over the month.
"""
        }
    ]

    # =========================================
    # 🧠 STREAM RESPONSE
    # =========================================
    response_text = ""
    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text.strip()


def extract_memory_llm_call(prompt):
    from ollama import Client

    client = Client(
        host="https://ollama.com",
        headers={'Authorization': f'Bearer {OLLAMA_API_KEY}'}
    )

    messages = [
        {"role": "system", "content": "You extract stable behavioral patterns."},
        {"role": "user", "content": prompt}
    ]

    response_text = ""

    for part in client.chat("gpt-oss:20b-cloud", messages=messages, stream=True):
        response_text += part.get("message", {}).get("content", "")

    return response_text