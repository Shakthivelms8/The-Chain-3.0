import os
import json
import re
from datetime import datetime

from accounts.llm_processor import extract_memory_llm_call


# -----------------------------------------
# 🧠 INITIAL MEMORY STRUCTURE
# -----------------------------------------
def init_memory():
    return {
        "identity": {"goals": [], "values": [], "interests": []},
        "behavioral": {"patterns": [], "habits": [], "triggers": []},
        "cognitive": {"thinking_patterns": [], "beliefs": []},
        "emotional": {"tendencies": [], "recurring_states": []},
        "operational": {"productivity_style": [], "energy_patterns": []},
        "growth": {"strengths": [], "improvements": []},
        "meta": {"last_updated": ""}
    }


# -----------------------------------------
# 📂 LOAD / SAVE
# -----------------------------------------
def load_memory(path):
    if not os.path.exists(path):
        return init_memory()
    with open(path, "r") as f:
        return json.load(f)


def save_memory(memory, path):
    with open(path, "w") as f:
        json.dump(memory, f, indent=2)


# -----------------------------------------
# 🧠 SAFE JSON EXTRACTION (🔥 KEY FIX)
# -----------------------------------------
def extract_json_safe(text):
    text = text.strip()

    # remove markdown ```json
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*", "", text)
        text = text.rstrip("```").strip()

    # try direct parse
    try:
        return json.loads(text)
    except:
        pass

    # fallback: extract JSON block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            pass

    return {}


# -----------------------------------------
# 🧠 LLM EXTRACTION
# -----------------------------------------
def extract_memory_llm(insight, processed):

    sample_entries = processed.get("entries", [])[:10]

    prompt = f"""
You are building a long-term behavioral memory of a user.

Extract ONLY stable and recurring patterns.

STRICT RULES:
- Output valid JSON ONLY
- No explanation
- Max 2–3 items per category

FORMAT:
{{
  "behavioral": {{
    "patterns": [],
    "habits": [],
    "triggers": []
  }},
  "cognitive": {{
    "thinking_patterns": [],
    "beliefs": []
  }},
  "emotional": {{
    "tendencies": [],
    "recurring_states": []
  }}
}}

DATA:

INSIGHT:
{json.dumps(insight, indent=2)}

SAMPLE ENTRIES:
{json.dumps(sample_entries, indent=2)}
"""

    try:
        response = extract_memory_llm_call(prompt)

        print("🧠 RAW MEMORY RESPONSE:", response)

        parsed = extract_json_safe(response)

        if not parsed:
            print("⚠️ Memory JSON parse failed")
            return {}

        return parsed

    except Exception as e:
        print("⚠️ Memory LLM failed:", e)
        return {}


# -----------------------------------------
# 🔥 MERGE LOGIC
# -----------------------------------------
def update_list(existing_list, new_items, month):

    for item in new_items:
        item = item.strip().lower()

        if not item:
            continue

        match = next((e for e in existing_list if e["value"] == item), None)

        if match:
            match["observations"] += 1
            match["confidence"] = min(1.0, match["confidence"] + 0.1)
            match["last_seen"] = month
        else:
            existing_list.append({
                "value": item,
                "confidence": 0.5,
                "observations": 1,
                "last_seen": month
            })

    # decay old memory
    for e in existing_list:
        if e["last_seen"] != month:
            e["confidence"] = max(0.1, e["confidence"] - 0.05)


def merge_memory(memory, extracted, month):

    for section, categories in extracted.items():
        if section not in memory:
            continue

        for category, items in categories.items():
            if category not in memory[section]:
                continue

            update_list(memory[section][category], items, month)


# -----------------------------------------
# 🚀 MAIN ENGINE
# -----------------------------------------
def run_memory_engine(user_id, month_id):

    base_path = os.path.join("media/reports", str(user_id))
    memory_path = os.path.join(base_path, "memory.json")

    month_path = os.path.join(
        base_path,
        month_id[:4],
        month_id
    )

    insight_file = os.path.join(month_path, "compiled", f"insight_{month_id}.json")
    processed_file = os.path.join(month_path, "processed", f"{month_id}.json")

    if not os.path.exists(insight_file):
        print("⚠️ No insight file → skipping memory")
        return None

    with open(insight_file, "r") as f:
        insight = json.load(f)

    if os.path.exists(processed_file):
        with open(processed_file, "r") as f:
            processed = json.load(f)
    else:
        processed = {}

    memory = load_memory(memory_path)

    # =========================================
    # 🔥 LLM EXTRACTION
    # =========================================
    extracted = extract_memory_llm(insight, processed)

    if not extracted:
        print("⚠️ Empty extraction → skipping merge")
        return memory_path

    # =========================================
    # 🔥 MERGE
    # =========================================
    merge_memory(memory, extracted, month_id)

    memory["meta"]["last_updated"] = datetime.now().strftime("%Y-%m-%d")

    save_memory(memory, memory_path)

    print(f"🧠 Memory updated → {memory_path}")

    return memory_path