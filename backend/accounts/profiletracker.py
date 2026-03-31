import os
import json
from datetime import datetime

BASE_PATH = "media/profile_history"


def track_profile_change(user, change_type, data):
    try:
        user_id = user.user.id
        now = datetime.now()
        month_id = now.strftime("%Y-%m")

        dir_path = os.path.join(BASE_PATH, str(user_id))
        os.makedirs(dir_path, exist_ok=True)

        file_path = os.path.join(dir_path, f"{month_id}.json")

        # 🔥 Normalize data (important for goalsheet)
        if isinstance(data, str):
            data = {"content": data}

        # Load existing file
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                content = json.load(f)
        else:
            content = {"entries": []}

        entries = content.get("entries", [])

        # 🔍 Find last full_data for this type
        previous_data = {}
        for entry in reversed(entries):
            if entry.get("type") == change_type:
                previous_data = entry.get("full_data", {})
                break

        # 🔥 Compute changes (diff)
        changes = {}
        for key, value in data.items():
            old_value = previous_data.get(key)

            if old_value != value:
                changes[key] = {
                    "from": old_value,
                    "to": value
                }

        # 🚫 If no actual change, skip logging
        if not changes:
            return

        # ✅ Append new entry
        entries.append({
            "timestamp": now.isoformat(),
            "type": change_type,
            "changes": changes,
            "full_data": data  # snapshot for future diffs
        })

        content["entries"] = entries

        # 💾 Save safely
        with open(file_path, "w") as f:
            json.dump(content, f, indent=2, default=str)

    except Exception as e:
        print("PROFILE TRACK ERROR:", e)