"""Draw real library references from x-girl for zero-input or fresh-direction briefs.

Run from the skill root:
    python3 scripts/draw_refs.py
    python3 scripts/draw_refs.py --no-cute --seed 7
    python3 scripts/draw_refs.py --role 组内动作补充 --exclude P200

Library images are for analysis only and are never uploaded to the image generator.
"""
import argparse
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import history_memory  # noqa: E402

REFERENCE_MODE = "露点"

CUTE_KEYWORDS = (
    "兔耳",
    "猫耳",
    "水手服",
    "双马尾",
    "玩偶",
    "毛绒项圈",
    "女仆",
    "洛丽塔",
    "贴纸遮挡",
    "吐舌",
    "cos",
    "Cos",
)

ROLES = {
    "主姿态与穿搭参考": (
        ("pose", "composition", "styling"),
        ("styling", "pose", "composition", "expression", "scene", "lighting"),
        "定向参照穿搭剪裁、身体重心与观看距离怎样一起成立",
    ),
    "组内动作补充": (
        ("pose", "composition"),
        ("pose", "composition", "expression"),
        "借有需要的分张姿势与机位变化（如坐姿、靠墙、低角度仰拍或对镜），保持同套穿搭与统一光影，不另起新场景",
    ),
    "环境参考": (("scene", "background"), ("scene", "background", "composition"),
                 "借空间结构、支撑位置和人物与背景的距离"),
    "造型参考": (("styling",), ("styling",),
                 "借剪裁、穿法、配色、材质或妆发关系"),
    "姿态表情参考": (("pose", "expression"), ("pose", "expression", "composition"),
                     "借身体重心、眼神与观看位置之间的关系"),
    "光影质感参考": (("lighting", "finish"), ("lighting", "finish"),
                     "借光源的方向、落点、成像层次或材质反光"),
}
GROUP_FACETS = {
    "场景参考": "scene",
    "背景参考": "background",
    "妆造参考": "styling",
    "表情参考": "expression",
    "动作参考": "pose",
    "构图参考": "composition",
    "光影参考": "lighting",
    "质感参考": "finish",
}


def visible(record, facets):
    return all(record["visual"]["facets"][name]["evidence"] != "not_visible" for name in facets)


def record_text(record):
    parts = [record.get("title", "")]
    for facet in record["visual"]["facets"].values():
        parts.extend(facet.get("tags", []))
        parts.append(facet.get("observation", ""))
    return " ".join(parts)


def has_excluded_tag(record, excluded_tags):
    if not excluded_tags:
        return False
    haystack = record_text(record)
    return any(tag in haystack for tag in excluded_tags)


def matches_editorial(record, vibes=(), hooks=(), palette=""):
    editorial = record.get("visual", {}).get("editorial") or {}
    if vibes:
        v_text = " ".join(editorial.get("vibe", ())).casefold()
        if not any(term.casefold() in v_text for term in vibes):
            return False
    if hooks:
        h_text = " ".join(editorial.get("hook", ())).casefold()
        if not any(term.casefold() in h_text for term in hooks):
            return False
    if palette:
        p_text = str(editorial.get("palette_family", "")).casefold()
        if palette.casefold() not in p_text:
            return False
    return True


def describe(record, role):
    facets = record["visual"]["facets"]
    item = {
        "role": role,
        "role_note": "仅作首轮随机抽样栏位，不做最终参考分工；开图后请按该图最出彩的强项自主决定学什么，可换维度、身兼多维、淘汰或延伸。",
        "id": record["id"],
        "mode": record.get("mode", ""),
        "title": record["title"],
        "file": str((ROOT / record["file"]).resolve()),
        "borrow": "先看原图再定：优先提炼这张图最出彩的视觉强项作灵感与信息源，允许换维度或在其基础上延伸，不强制按抽样栏位照搬",
        "observations": {
            name: facets[name]["observation"]
            for name in facets
            if facets[name]["evidence"] != "not_visible"
        },
        "transferable_mechanism": record["visual"]["transferable_mechanism"],
        "limitations": record["visual"]["limitations"],
    }
    if record["visual"].get("editorial"):
        item["editorial"] = record["visual"]["editorial"]
    return item


def draw(records, rng, exclude=(), excluded_tags=(), *,
         role="主姿态与穿搭参考", anchor=None, limit=1,
         vibes=(), hooks=(), palette="", soft_editorial=False):
    if limit < 1:
        raise ValueError("--limit must be positive")
    used = set(exclude)
    anchor_record = next((row for row in records if row["id"] == anchor and row.get("mode") == REFERENCE_MODE), None) if anchor else None
    if anchor and anchor_record is None:
        raise ValueError(f"Unknown anchor: {anchor}")
    if anchor_record:
        used.add(anchor)
    required = (GROUP_FACETS[role],) if role in GROUP_FACETS else ROLES[role][0]
    base_pool = [
        row for row in records
        if row.get("mode") == REFERENCE_MODE and row["id"] not in used
        and not has_excluded_tag(row, excluded_tags) and visible(row, required)
    ]
    has_editorial = bool(vibes or hooks or palette)
    if has_editorial:
        matched = [row for row in base_pool if matches_editorial(row, vibes=vibes, hooks=hooks, palette=palette)]
        if soft_editorial and len(matched) < limit:
            rest = [row for row in base_pool if row not in matched]
            rng.shuffle(matched)
            rng.shuffle(rest)
            pool = matched + rest
        else:
            rng.shuffle(matched)
            pool = matched
    else:
        pool = base_pool
        rng.shuffle(pool)
    if anchor_record and role == "组内动作补充":
        anchor_tags = set(anchor_record["visual"]["facets"]["composition"]["tags"])
        pool.sort(key=lambda row: bool(anchor_tags.intersection(row["visual"]["facets"]["composition"]["tags"])))
    return [describe(row, role) for row in pool[:limit]]


def draw_group(records, rng, exclude, excluded_tags, *, vibes=(), hooks=(), palette=""):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        selected = draw(
            records, rng, used, excluded_tags, role=role,
            vibes=vibes, hooks=hooks, palette=palette, soft_editorial=True,
        )
        picks.extend(selected)
        used.update(pick["id"] for pick in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=(REFERENCE_MODE,), default=REFERENCE_MODE, help="Optional legacy spelling of the active reference pool")
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--vibe", action="append", default=[], help="Prefer/filter editorial vibe keyword; repeatable")
    parser.add_argument("--hook", action="append", default=[], help="Prefer/filter visual hook keyword; repeatable")
    parser.add_argument("--palette", default="", help="Prefer/filter palette family keyword")
    parser.add_argument("--exclude", action="append", default=[], metavar="P_ID", help="Skip a reference ID; repeatable")
    parser.add_argument("--avoid-recent", type=int, default=0, metavar="N",
                        help="Auto-exclude references used in the last N recorded shoots from global history")
    parser.add_argument("--history", default=None, help="Override global history JSON path for --avoid-recent")
    parser.add_argument("--exclude-tag", action="append", default=[], metavar="TAG", help="Exclude records matching tag/text; repeatable")
    parser.add_argument("--no-cute", action="store_true", help="Exclude cute/cosplay tags (bunny/cat ears, sailor suit, twin tails, etc.)")
    parser.add_argument("--role", choices=(*ROLES, *GROUP_FACETS), help="Draw only the requested reference role")
    parser.add_argument("--anchor", metavar="P_ID", help="Prefer a different composition when supplementing")
    parser.add_argument("--limit", type=int, help="Number for a targeted draw; without --role uses 主姿态与穿搭参考")
    args = parser.parse_args()

    records = json.loads((ROOT / "assets/references/manifest.json").read_text(encoding="utf-8"))
    excluded_tags = list(args.exclude_tag)
    if args.no_cute:
        excluded_tags.extend(CUTE_KEYWORDS)
    avoided_recent = history_memory.recent_excluded_refs(last=args.avoid_recent, path=args.history) if args.avoid_recent > 0 else []
    combined_exclude = list(args.exclude) + avoided_recent

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    targeted = args.role is not None or args.anchor is not None or args.limit is not None
    role = args.role or "主姿态与穿搭参考"
    limit = args.limit if args.limit is not None else 1
    try:
        if targeted:
            picks = draw(
                records, rng, combined_exclude, excluded_tags, role=role,
                anchor=args.anchor, limit=limit,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
            )
        else:
            picks = draw_group(
                records, rng, combined_exclude, excluded_tags,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
            )
    except ValueError as exc:
        parser.error(str(exc))

    picked_roles = {pick["role"] for pick in picks}
    expected_roles = (role,) if targeted else tuple(GROUP_FACETS)
    expected_count = limit if targeted else len(GROUP_FACETS)
    status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    first_step = ("逐张打开返回的 file，判断这张图最出彩的地方能否补足本次画面缺口，也允许改用到更合适的维度。" if targeted else
                  "逐张打开整组候选原图，看完再确定画面目标、取舍和组合。比较每张图最出彩的可见关系，允许换维度、一图多用、同一维度组合多张或淘汰不合拍的图，再按实际缺口补图。")
    payload = {
        "seed": seed,
        "mode": args.mode,
        "reference_status": status,
        "no_cute": args.no_cute,
        "missing_roles": [role for role in expected_roles if role not in picked_roles],
        "next_steps": [
            first_step,
            "把留用参考当灵感与信息源：提炼它最强的一处视觉机制后可结合角色主动延伸，绝不为了迁就抽样栏位去借一张图最平庸的维度。",
            "每张留用图写出实际改变或延伸出的设计决定；弱图直接淘汰，用 --exclude 跳过已看图。",
            "库图只用于视觉分析；生成附件按用户授权使用。",
        ],
        "references": picks,
    }
    if avoided_recent:
        payload["avoided_recent_refs"] = avoided_recent
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
