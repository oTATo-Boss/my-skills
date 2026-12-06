"""Draw real library references for zero-input briefs; the agent still designs from the images.

Run from the skill root:
    python3 scripts/draw_refs.py              # one candidate per visual facet
    python3 scripts/draw_refs.py --seed 7     # reproducible group
    python3 scripts/draw_refs.py --role 造型参考 --anchor R12 --exclude R40

Use to explore a direction or fill a named reference gap. Library images are for
analysis only and are never uploaded to the image generator.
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

SCENE_CLASSES = ("室内", "室外", "车内")

# role: (facets that must be visible, facets reported to the agent, what to borrow)
ROLES = {
    "主参考": (("scene", "background", "lighting"), ("scene", "background", "lighting", "finish", "composition"),
             "为已有方向定向查找能同时交代场景、光影与视点的实图"),
    "环境参考": (("scene", "background"), ("scene", "background", "composition"),
             "借可用的空间结构、人物与背景的距离或背景层次"),
    "造型参考": (("styling",), ("styling",),
             "借妆发、剪裁、衣料、配色或配饰中能决定画面的一处关系"),
    "姿态表情参考": (("pose", "expression"), ("pose", "expression", "composition"),
               "借身体支撑、姿态、视线或表情，以及使它成立的机位关系"),
    "光影质感参考": (("lighting", "finish"), ("lighting", "finish"),
               "借可迁移的光源落点、人物与背景的明暗关系或手机成像质感"),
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


def scene_class(record):
    tags = record["visual"]["facets"]["scene"]["tags"]
    return next((tag for tag in tags if tag in SCENE_CLASSES), None)


def visible(record, facets):
    return all(record["visual"]["facets"][name]["evidence"] != "not_visible" for name in facets)


def eligible(record, role):
    required = (GROUP_FACETS[role],) if role in GROUP_FACETS else ROLES[role][0]
    if not visible(record, required):
        return False
    if role in ("主参考", "环境参考", "场景参考"):
        return scene_class(record) is not None and record.get("partial") is not True
    if role == "姿态表情参考":
        return record.get("partial") is not True
    return True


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
        "title": record["title"],
        "file": str((ROOT / record["file"]).resolve()),
        "borrow": "先看原图再定：优先提炼这张图最出彩的视觉强项作灵感与信息源，允许换维度或在其基础上延伸，不强制按抽样栏位照搬",
        "observations": {name: facets[name]["observation"] for name in facets
                         if facets[name]["evidence"] != "not_visible"},
        "transferable_mechanism": record["visual"]["transferable_mechanism"],
        "limitations": record["visual"]["limitations"],
    }
    if record["visual"].get("editorial"):
        item["editorial"] = record["visual"]["editorial"]
    return item


def draw(records, rng, exclude=(), scenes=(), *, role="主参考", anchor=None, limit=1,
         vibes=(), hooks=(), palette="", soft_editorial=False):
    if limit < 1:
        raise ValueError("--limit must be positive")
    used = set(exclude)
    anchor_record = next((row for row in records if row["id"] == anchor), None) if anchor else None
    if anchor and anchor_record is None:
        raise ValueError(f"Unknown anchor: {anchor}")
    if anchor_record:
        used.add(anchor)
    allowed_scenes = set(scenes)
    base_pool = [
        row for row in records
        if row["id"] not in used and eligible(row, role)
        and (not allowed_scenes or scene_class(row) in allowed_scenes)
    ]
    has_editorial_filter = bool(vibes or hooks or palette)
    if has_editorial_filter:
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
    anchor_scene = scene_class(anchor_record) if anchor_record else None
    if anchor_scene and role != "主参考":
        pool.sort(key=lambda row: scene_class(row) != anchor_scene)
    return [describe(row, role) for row in pool[:limit]]


def draw_group(records, rng, exclude=(), scenes=(), *, vibes=(), hooks=(), palette=""):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        role_scenes = scenes if role == "场景参考" else ()
        selected = draw(
            records, rng, used, scenes=role_scenes, role=role,
            vibes=vibes, hooks=hooks, palette=palette, soft_editorial=True,
        )
        picks.extend(selected)
        used.update(item["id"] for item in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--exclude", action="append", default=[], metavar="R_ID",
                        help="Skip a rejected reference; repeatable")
    parser.add_argument("--scene", action="append", default=[], choices=SCENE_CLASSES,
                        help="Restrict the scene candidates in a group, or the requested role in a targeted draw")
    parser.add_argument("--vibe", action="append", default=[],
                        help="Prefer or filter by editorial vibe keyword; repeatable")
    parser.add_argument("--hook", action="append", default=[],
                        help="Prefer or filter by visual hook keyword; repeatable")
    parser.add_argument("--palette", default="",
                        help="Prefer or filter by palette family keyword")
    parser.add_argument("--avoid-recent", type=int, default=0, metavar="N",
                        help="Auto-exclude references used in the last N recorded shoots from global history")
    parser.add_argument("--history", default=None,
                        help="Override global history JSON path for --avoid-recent")
    parser.add_argument("--role", choices=(*ROLES, *GROUP_FACETS), help="Draw only the requested reference role")
    parser.add_argument("--anchor", metavar="R_ID", help="Prefer the same scene class when supplementing")
    parser.add_argument("--limit", type=int, help="Number for a targeted draw (defaults to 主参考 when --role is omitted)")
    args = parser.parse_args()
    records = json.loads((ROOT / "assets/reference-covers/manifest.json").read_text())
    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    targeted = args.role is not None or args.anchor is not None or args.limit is not None
    role = args.role or "主参考"
    limit = args.limit if args.limit is not None else 1
    avoided_recent = history_memory.recent_excluded_refs(last=args.avoid_recent, path=args.history) if args.avoid_recent > 0 else []
    combined_exclude = list(args.exclude) + avoided_recent
    try:
        if targeted:
            picks = draw(
                records, rng, combined_exclude, scenes=args.scene, role=role,
                anchor=args.anchor, limit=limit,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
            )
        else:
            picks = draw_group(
                records, rng, combined_exclude, scenes=args.scene,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
            )
    except ValueError as exc:
        parser.error(str(exc))
    picked_roles = {pick["role"] for pick in picks}
    expected_roles = (role,) if targeted else tuple(GROUP_FACETS)
    missing_roles = [role for role in expected_roles if role not in picked_roles]
    expected_count = limit if targeted else len(GROUP_FACETS)
    status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    first_step = ("逐张打开 file，判断这张图最出彩的地方是否能补足本次画面缺口，也允许改用到更合适的维度。" if targeted else
                  "逐张打开整组候选原图，看完再确定画面目标、取舍和组合。比较每张图最出彩的可见关系，允许换维度、一图多用、同一维度组合多张或淘汰不合拍的图，再按实际缺口补图。")
    output = {
        "seed": seed,
        "reference_status": status,
        "next_steps": [
            first_step,
            "把留用参考当灵感与信息源：提炼它最强的一处视觉机制后可结合角色主动延伸，绝不为了迁就抽样栏位去借一张图最平庸的维度。",
            "给每张留用图写出实际改变或延伸出的设计决定；不合拍的直接淘汰，用 --exclude 跳过已看图。",
            "库图只用于视觉分析；生成附件按用户授权使用。",
        ],
        "missing_roles": missing_roles,
        "references": picks,
    }
    if avoided_recent:
        output["avoided_recent_refs"] = avoided_recent
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
