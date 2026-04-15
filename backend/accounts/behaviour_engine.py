import os
import json
from statistics import mean
from datetime import datetime, timedelta


# =========================================
# 📊 BASIC UTILITIES
# =========================================
def get_series(entries, key):
    return [e["metrics"][key] for e in entries]


def compute_trend(series):
    if len(series) < 3:
        return "stable"

    n = len(series)
    first = mean(series[:n // 3])
    last = mean(series[-n // 3:])

    if last > first + 0.1:
        return "improving"
    elif last < first - 0.1:
        return "declining"
    return "stable"


def compute_volatility(series):
    if len(series) < 2:
        return 0
    diffs = [abs(series[i] - series[i - 1]) for i in range(1, len(series))]
    return round(mean(diffs), 3)


def detect_behavior_pattern(activity, avoidance):
    return "avoidance_dominant" if mean(avoidance) > mean(activity) else "action_oriented"


# =========================================
# 🔥 PHASE CLASSIFICATION (NEW)
# =========================================
def classify_phase(phase_entries):

    valence = [e["metrics"]["emotional_valence"] for e in phase_entries]
    energy = [e["metrics"]["energy_score"] for e in phase_entries]
    activity = [e["metrics"]["activity_score"] for e in phase_entries]
    avoidance = [e["metrics"]["avoidance_score"] for e in phase_entries]

    avg_val = mean(valence)
    avg_energy = mean(energy)
    avg_activity = mean(activity)
    avg_avoid = mean(avoidance)

    if avg_val < -0.4 and avg_energy < 0.3:
        return "burnout_phase", ["low_energy", "negative_valence"]

    if avg_val > -0.2 and avg_energy > 0.4 and avg_activity > avg_avoid:
        return "recovery_phase", ["energy_gain", "activity_increase"]

    if avg_val > 0.4 and avg_activity > 0.6:
        return "momentum_phase", ["positive_valence", "high_activity"]

    if avg_avoid > avg_activity:
        return "drift_phase", ["avoidance_dominant"]

    return "stable_phase", ["balanced"]


def detect_phases(entries):

    phases = []
    current = []
    current_type = None

    def get_type(val):
        if val <= -0.3:
            return "low"
        elif val >= 0.3:
            return "positive"
        return "neutral"

    for e in entries:
        val = e["metrics"]["emotional_valence"]
        ptype = get_type(val)

        if current_type is None:
            current_type = ptype
            current = [e]

        elif current_type == ptype:
            current.append(e)

        else:
            label, signals = classify_phase(current)

            phases.append({
                "type": current_type,
                "label": label,
                "start": current[0]["date"],
                "end": current[-1]["date"],
                "length": len(current),
                "signals": signals
            })

            current = [e]
            current_type = ptype

    if current:
        label, signals = classify_phase(current)

        phases.append({
            "type": current_type,
            "label": label,
            "start": current[0]["date"],
            "end": current[-1]["date"],
            "length": len(current),
            "signals": signals
        })

    return phases


# =========================================
# 🔁 TRANSFORMATION ANALYSIS (NEW)
# =========================================
def get_previous_month(month_id):
    dt = datetime.strptime(month_id + "-01", "%Y-%m-%d")
    prev = dt.replace(day=1) - timedelta(days=1)
    return prev.strftime("%Y-%m")


def analyze_transformation(user_id, month_id, current_insight, compiled):

    prev_month = get_previous_month(month_id)

    base_path = os.path.join("media/reports", str(user_id))

    prev_compiled_path = os.path.join(
        base_path,
        prev_month[:4],
        prev_month,
        "compiled",
        f"{prev_month}.json"
    )

    prev_insight_path = os.path.join(
        base_path,
        prev_month[:4],
        prev_month,
        "compiled",
        f"insight_{prev_month}.json"
    )

    if not os.path.exists(prev_compiled_path) or not os.path.exists(prev_insight_path):
        return {}

    with open(prev_compiled_path) as f:
        prev_compiled = json.load(f)

    with open(prev_insight_path) as f:
        prev_insight = json.load(f)

    curr_avg = compiled.get("aggregates", {})
    prev_avg = prev_compiled.get("aggregates", {})

    delta_valence = curr_avg.get("avg_valence", 0) - prev_avg.get("avg_valence", 0)
    delta_energy = curr_avg.get("avg_energy", 0) - prev_avg.get("avg_energy", 0)

    if delta_valence > 0.2:
        trend = "improvement"
    elif delta_valence < -0.2:
        trend = "decline"
    else:
        trend = "stability"

    prev_pattern = prev_insight["patterns"]["dominant_behavior"]
    curr_pattern = current_insight["patterns"]["dominant_behavior"]

    return {
        "trend": trend,
        "valence_change": round(delta_valence, 3),
        "energy_change": round(delta_energy, 3),
        "pattern_shift": prev_pattern != curr_pattern,
        "from_pattern": prev_pattern,
        "to_pattern": curr_pattern
    }


# =========================================
# 🚀 MAIN ENGINE
# =========================================
def run_behavior_engine(user_id, month_id):

    base_path = os.path.join(
        "media/reports",
        str(user_id),
        month_id[:4],
        month_id
    )

    compiled_file = os.path.join(base_path, "compiled", f"{month_id}.json")
    insight_file = os.path.join(base_path, "compiled", f"insight_{month_id}.json")

    if not os.path.exists(compiled_file):
        print("⚠️ No compiled file")
        return None

    with open(compiled_file, "r") as f:
        compiled = json.load(f)

    entries = compiled.get("entries", [])

    if not entries:
        print("⚠️ No entries")
        return None

    valence = get_series(entries, "emotional_valence")
    energy = get_series(entries, "energy_score")
    activity = get_series(entries, "activity_score")
    avoidance = get_series(entries, "avoidance_score")

    dominant = detect_behavior_pattern(activity, avoidance)

    insight = {
        "month": month_id,

        "trends": {
            "emotional_trend": compute_trend(valence),
            "energy_trend": compute_trend(energy)
        },

        "patterns": {
            "dominant_behavior": dominant
        },

        "stability": {
            "volatility_score": compute_volatility(valence)
        },

        "phases": detect_phases(entries)
    }

    # 🔥 ADD TRANSFORMATION
    transformation = analyze_transformation(user_id, month_id, insight, compiled)
    insight["transformation"] = transformation

    with open(insight_file, "w") as f:
        json.dump(insight, f, indent=2)

    print(f"🔥 Insight generated → {insight_file}")

    return insight_file