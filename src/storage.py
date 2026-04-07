import json
import os
import re
from datetime import datetime


def _sanitize(name: str) -> str:
    """Convert a user-provided name into a safe filename (no extension)."""
    name = name.strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s]+", "_", name)
    name = name[:80]
    return name or "strategy_plan"


def save_analysis(data: dict, plan_name: str = "") -> str:
    folder = "data/processed"
    os.makedirs(folder, exist_ok=True)

    base = _sanitize(plan_name) if plan_name else f"strategy_plan_{datetime.now().strftime('%Y_%m_%d')}"

    # Avoid overwriting an existing file
    filepath = os.path.join(folder, f"{base}.json")
    counter = 1
    while os.path.exists(filepath):
        filepath = os.path.join(folder, f"{base}_{counter}.json")
        counter += 1

    data["plan_name"] = plan_name.strip() if plan_name else base

    with open(filepath, "w") as f:
        json.dump(data, f, indent=4)

    return filepath


def rename_plan(old_filename: str, new_name: str, folder: str = "data/processed") -> str:
    """Rename a saved plan file and update the plan_name field inside it."""
    old_path = os.path.join(folder, old_filename)
    if not os.path.exists(old_path):
        raise FileNotFoundError(f"{old_filename} not found.")

    with open(old_path, "r") as f:
        data = json.load(f)

    new_base = _sanitize(new_name)
    new_path = os.path.join(folder, f"{new_base}.json")

    counter = 1
    while os.path.exists(new_path) and new_path != old_path:
        new_path = os.path.join(folder, f"{new_base}_{counter}.json")
        counter += 1

    data["plan_name"] = new_name.strip()

    with open(new_path, "w") as f:
        json.dump(data, f, indent=4)

    if new_path != old_path:
        os.remove(old_path)

    return os.path.basename(new_path)


def save_progress(filename: str, progress: dict, folder: str = "data/processed"):
    """Write the progress dict back into an existing plan JSON file."""
    filepath = os.path.join(folder, filename)
    with open(filepath, "r") as f:
        data = json.load(f)
    data["progress"] = progress
    with open(filepath, "w") as f:
        json.dump(data, f, indent=4)


def append_update_log(filename: str, entry: dict, folder: str = "data/processed"):
    """Append a single update entry to the plan's updates_log list."""
    filepath = os.path.join(folder, filename)
    with open(filepath, "r") as f:
        data = json.load(f)
    data.setdefault("updates_log", []).append(entry)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=4)
