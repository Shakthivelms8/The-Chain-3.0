from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

import json
from datetime import datetime


BASE_PATH = "profile_history"


def track_profile_change(user, change_type, data):
    try:
        user_id = user.user.id
        now = datetime.now()
        month_id = now.strftime("%Y-%m")

        file_path = f"{BASE_PATH}/{user_id}/{month_id}.json"

        # 🔥 Normalize data
        if isinstance(data, str):
            data = {"content": data}

        # -----------------------------------------
        # 📂 LOAD EXISTING (S3 SAFE)
        # -----------------------------------------
        if default_storage.exists(file_path):
            with default_storage.open(file_path, "r") as f:
                content = json.load(f)
        else:
            content = {"entries": []}

        entries = content.get("entries", [])

        # -----------------------------------------
        # 🔍 FIND PREVIOUS STATE
        # -----------------------------------------
        previous_data = {}
        for entry in reversed(entries):
            if entry.get("type") == change_type:
                previous_data = entry.get("full_data", {})
                break

        # -----------------------------------------
        # 🔥 COMPUTE DIFF
        # -----------------------------------------
        changes = {}
        for key, value in data.items():
            old_value = previous_data.get(key)

            if old_value != value:
                changes[key] = {
                    "from": old_value,
                    "to": value
                }

        # 🚫 Skip if no change
        if not changes:
            return

        # -----------------------------------------
        # ✅ APPEND ENTRY
        # -----------------------------------------
        entries.append({
            "timestamp": now.isoformat(),
            "type": change_type,
            "changes": changes,
            "full_data": data
        })

        content["entries"] = entries

        # -----------------------------------------
        # 💾 SAVE (S3 SAFE)
        # -----------------------------------------
        default_storage.save(
            file_path,
            ContentFile(json.dumps(content, indent=2, default=str))
        )

    except Exception as e:
        print("PROFILE TRACK ERROR:", e)