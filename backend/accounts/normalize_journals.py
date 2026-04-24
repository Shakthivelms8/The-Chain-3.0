from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

import json
from statistics import mean


# -----------------------------------------
# 🧠 BASIC MAPS
# -----------------------------------------
EMOTION_VALENCE = {
    "happy": 0.7,
    "calm": 0.5,
    "neutral": 0.0,
    "sad": -0.6,
    "anxious": -0.7,
    "angry": -0.8,
    "tired": -0.4,
    "motivated": 0.8,
    "overwhelmed": -0.7,
    "unknown": 0.0
}

ENERGY_MAP = {
    "high": 0.8,
    "medium": 0.5,
    "low": 0.3,
    "very low": 0.1,
    "unknown": 0.3
}


def clamp(v):
    return max(0.0, min(1.0, v))


# -----------------------------------------
# 🔥 CORE NORMALIZATION
# -----------------------------------------
def normalize_entry(analysis):

    emotion = analysis.get("emotion", "unknown").lower()
    energy = analysis.get("energy_level", "unknown").lower()
    tags = " ".join(analysis.get("behavior_tags", [])).lower()

    valence = EMOTION_VALENCE.get(emotion, 0.0)
    energy_score = ENERGY_MAP.get(energy, 0.3)

    activity = 0.4
    avoidance = 0.6

    if "worked" in tags or "progress" in tags:
        activity += 0.2

    if "procrastination" in tags or "delay" in tags:
        avoidance += 0.2

    reflection = 0.2
    if analysis.get("reflection_detected"):
        reflection += 0.3

    return {
        "emotional_valence": valence,
        "energy_score": clamp(energy_score),
        "activity_score": clamp(activity),
        "avoidance_score": clamp(avoidance),
        "reflection_score": clamp(reflection)
    }


# -----------------------------------------
# 🚀 MAIN FUNCTION (S3 SAFE)
# -----------------------------------------
def build_compiled_month(user_id, month_id):

    base_path = f"reports/{user_id}/{month_id[:4]}/{month_id}"

    processed_file = f"{base_path}/processed/{month_id}.json"
    output_path = f"{base_path}/compiled/{month_id}.json"

    # -----------------------------------------
    # READ FROM S3
    # -----------------------------------------
    if not default_storage.exists(processed_file):
        print("⚠️ No processed file found")
        return None

    with default_storage.open(processed_file, "r") as f:
        data = json.load(f)

    compiled_entries = []

    for entry in data.get("entries", []):
        metrics = normalize_entry(entry.get("analysis", {}))

        compiled_entries.append({
            "date": entry["date"],
            "metrics": metrics
        })

    # -----------------------------------------
    # AGGREGATES
    # -----------------------------------------
    def avg(key):
        values = [e["metrics"][key] for e in compiled_entries]
        return round(mean(values), 3) if values else 0

    compiled = {
        "month": month_id,
        "total_entries": len(compiled_entries),
        "entries": compiled_entries,
        "aggregates": {
            "avg_valence": avg("emotional_valence"),
            "avg_energy": avg("energy_score"),
            "avg_activity": avg("activity_score"),
            "avg_avoidance": avg("avoidance_score"),
            "avg_reflection": avg("reflection_score")
        }
    }

    # -----------------------------------------
    # SAVE TO S3
    # -----------------------------------------
    default_storage.save(
        output_path,
        ContentFile(json.dumps(compiled, indent=2))
    )

    print(f"🔥 Compiled JSON created → {output_path}")

    return output_path