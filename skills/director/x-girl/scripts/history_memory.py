"""Global cross-session shoot memory for x-girl deduplication.

Stored outside the skill source directory (default: ~/.agents/state/x-girl/history.json)
so runtime history never pollutes the git repository or local skill sync.

Examples:
    python3 scripts/history_memory.py record --tier 发 --theme "深夜白床单反差自拍" \
        --vibe 日推白嫩纯欲 日常表里反差 \
        --hooks 极近贴脸压迫视角 细带蕾丝与肌肤边界 丝袜袜口与腿线质感 \
        --scene 室内 --palette 白底暖红粉撞色系 --lighting 高明度自然窗光清透直出 \
        --refs P102 P103 P104
    python3 scripts/history_memory.py recent --limit 5
    python3 scripts/history_memory.py exclude-refs --last 3
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

DEFAULT_HISTORY_PATH = Path.home() / ".agents" / "state" / "x-girl" / "history.json"
MAX_ENTRIES = 100


def resolve_history_path(explicit_path=None):
    if explicit_path:
        return Path(explicit_path).expanduser()
    env = os.environ.get("X_GIRL_HISTORY")
    if env:
        return Path(env).expanduser()
    return DEFAULT_HISTORY_PATH


def load_history(path=None):
    target = resolve_history_path(path)
    if not target.is_file():
        return []
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        return data["entries"]
    if isinstance(data, list):
        return data
    return []


def save_history(entries, path=None):
    target = resolve_history_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    trimmed = list(entries)[-MAX_ENTRIES:]
    payload = {"schema_version": 1, "entries": trimmed}
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(target)
    return target


def _clean_list(values):
    seen = []
    for item in values or ():
        text = str(item).strip()
        if text and text not in seen:
            seen.append(text)
    return seen


def record_entry(
    *,
    theme,
    media_type="image",
    tier="发",
    vibes=(),
    hooks=(),
    scene="",
    palette="",
    lighting="",
    refs=(),
    note="",
    path=None,
):
    theme_text = str(theme).strip()
    if not theme_text:
        raise ValueError("theme must be nonempty")
    entry = {
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "media_type": media_type,
        "tier": str(tier).strip(),
        "theme": theme_text,
        "vibes": _clean_list(vibes),
        "hooks": _clean_list(hooks),
        "scene_class": str(scene).strip(),
        "palette_family": str(palette).strip(),
        "lighting_recipe": str(lighting).strip(),
        "refs_used": _clean_list(refs),
    }
    if str(note).strip():
        entry["note"] = str(note).strip()
    entries = load_history(path)
    entries.append(entry)
    saved_to = save_history(entries, path)
    return entry, saved_to


def recent_entries(limit=5, path=None):
    if limit < 1:
        return []
    entries = load_history(path)
    return list(reversed(entries[-limit:]))


def recent_excluded_refs(last=3, path=None):
    if last < 1:
        return []
    entries = load_history(path)[-last:]
    refs = []
    for entry in entries:
        for ref in entry.get("refs_used", ()):
            if ref not in refs:
                refs.append(ref)
    return refs


def recent_summary(last=5, path=None):
    entries = recent_entries(limit=last, path=path)
    return {
        "history_file": str(resolve_history_path(path)),
        "count": len(entries),
        "recent_refs": recent_excluded_refs(last=last, path=path),
        "entries": entries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--history", default=None, help="Override history JSON path (defaults to ~/.agents/state/x-girl/history.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    rec = sub.add_parser("record", help="Record one completed image set or video to global memory")
    rec.add_argument("--media", choices=("image", "video"), default="image")
    rec.add_argument("--tier", choices=("发", "卖", "要"), default="发", help="Single-vector energy tier")
    rec.add_argument("--theme", required=True, help="Short shoot theme")
    rec.add_argument("--vibe", nargs="*", default=[], help="Vibe tags used")
    rec.add_argument("--hooks", nargs="*", default=[], help="Visual hooks used across the set")
    rec.add_argument("--scene", default="", help="Primary scene class (室内/室外/车内)")
    rec.add_argument("--palette", default="", help="Palette family used")
    rec.add_argument("--lighting", default="", help="Lighting/finish recipe used")
    rec.add_argument("--refs", nargs="*", default=[], help="Reference IDs used (e.g. P102 P103)")
    rec.add_argument("--note", default="", help="Optional brief note")

    show = sub.add_parser("recent", help="Show recent shoots for cross-session deduplication")
    show.add_argument("--limit", type=int, default=5)

    excl = sub.add_parser("exclude-refs", help="List reference IDs used in the last N shoots")
    excl.add_argument("--last", type=int, default=3)

    sub.add_parser("clear", help="Clear global history file")

    args = parser.parse_args()
    if args.command == "record":
        entry, saved_to = record_entry(
            theme=args.theme,
            media_type=args.media,
            tier=args.tier,
            vibes=args.vibe,
            hooks=args.hooks,
            scene=args.scene,
            palette=args.palette,
            lighting=args.lighting,
            refs=args.refs,
            note=args.note,
            path=args.history,
        )
        print(json.dumps({"status": "recorded", "history_file": str(saved_to), "entry": entry}, ensure_ascii=False, indent=2))
    elif args.command == "recent":
        print(json.dumps(recent_summary(last=args.limit, path=args.history), ensure_ascii=False, indent=2))
    elif args.command == "exclude-refs":
        refs = recent_excluded_refs(last=args.last, path=args.history)
        print(json.dumps({"last": args.last, "refs": refs}, ensure_ascii=False, indent=2))
    elif args.command == "clear":
        target = resolve_history_path(args.history)
        if target.is_file():
            target.unlink()
        print(json.dumps({"status": "cleared", "history_file": str(target)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
