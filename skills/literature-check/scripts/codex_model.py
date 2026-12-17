"""Print only the model recorded for this Codex turn, or nothing if uncertain."""

import json
import os
from pathlib import Path
import re
from uuid import UUID


def recorded_model(data):
    # A malformed value still conflicts with a real ID but is never printed.
    model = data["model"]
    return model if isinstance(model, str) else None


def active_model(stream, thread):
    header = json.loads(next(stream))
    if header["type"] != "session_meta" or header["payload"]["id"] != thread:
        return None

    turn = None
    models = set()
    observed = False
    for line in stream:
        record = json.loads(line)
        kind, data = record["type"], record["payload"]
        if kind == "session_meta":
            return None
        if kind == "event_msg":
            if data["type"] == "task_started":
                turn = data["turn_id"]
                models.clear()
                observed = False
            elif data["type"] in ("task_complete", "turn_aborted", "task_aborted"):
                turn = None
        elif turn and kind == "turn_context":
            if data["turn_id"] != turn:
                turn = None
            else:
                models.add(recorded_model(data))
        elif turn and kind == "token_usage_record" and data["turn_id"] == turn:
            if data["thread_id"] != thread:
                return None
            models.add(recorded_model(data))
            observed = True

    if isinstance(turn, str) and turn.strip() and observed and len(models) == 1:
        model = models.pop()
        if (isinstance(model, str)
                and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/+-]*", model)
                and model.rstrip(".,;:!").lower() != "unknown"):
            return model
    return None


def current_model():
    thread = os.environ.get("CODEX_THREAD_ID")
    if not thread or str(UUID(thread)) != thread:
        return None
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    sessions = home / "sessions"
    if not home.is_absolute() or sessions.is_symlink():
        return None
    # Match the entire thread suffix. Never open a neighboring or archived log.
    path, = sessions.rglob(f"rollout-*-{thread}.jsonl")
    if path.is_symlink() or not path.is_file():
        return None
    with path.open(encoding="utf-8") as stream:
        return active_model(stream, thread)


if __name__ == "__main__":
    try:
        result = current_model()
    except (OSError, ValueError, KeyError, TypeError, StopIteration, RuntimeError):
        # Missing, changing or unsupported logs must not leak private data via errors.
        result = None
    if result:
        print(result)
