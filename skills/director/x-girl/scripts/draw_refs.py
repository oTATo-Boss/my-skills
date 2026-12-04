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

ROOT = Path(__file__).resolve().parents[1]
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
GROUP_ROLES = ("环境参考", "造型参考", "姿态表情参考", "光影质感参考")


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


def describe(record, role):
    facets = record["visual"]["facets"]
    return {
        "role": role,
        "id": record["id"],
        "mode": record.get("mode", ""),
        "title": record["title"],
        "file": str((ROOT / record["file"]).resolve()),
        "borrow": ROLES[role][2],
        "observations": {
            name: facets[name]["observation"]
            for name in ROLES[role][1]
            if facets[name]["evidence"] != "not_visible"
        },
        "transferable_mechanism": record["visual"]["transferable_mechanism"],
        "limitations": record["visual"]["limitations"],
    }


def draw(records, rng, exclude=(), excluded_tags=(), *,
         role="主姿态与穿搭参考", anchor=None, limit=1):
    if limit < 1:
        raise ValueError("--limit must be positive")
    used = set(exclude)
    anchor_record = next((row for row in records if row["id"] == anchor and row.get("mode") == REFERENCE_MODE), None) if anchor else None
    if anchor and anchor_record is None:
        raise ValueError(f"Unknown anchor: {anchor}")
    if anchor_record:
        used.add(anchor)
    required = ROLES[role][0]
    pool = [
        row for row in records
        if row.get("mode") == REFERENCE_MODE and row["id"] not in used
        and not has_excluded_tag(row, excluded_tags) and visible(row, required)
    ]
    rng.shuffle(pool)
    if anchor_record and role == "组内动作补充":
        anchor_tags = set(anchor_record["visual"]["facets"]["composition"]["tags"])
        pool.sort(key=lambda row: bool(anchor_tags.intersection(row["visual"]["facets"]["composition"]["tags"])))
    return [describe(row, role) for row in pool[:limit]]


def draw_group(records, rng, exclude, excluded_tags):
    used = set(exclude)
    picks = []
    for role in GROUP_ROLES:
        selected = draw(records, rng, used, excluded_tags, role=role)
        picks.extend(selected)
        used.update(pick["id"] for pick in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=(REFERENCE_MODE,), default=REFERENCE_MODE, help="Optional legacy spelling of the active reference pool")
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--exclude", action="append", default=[], metavar="P_ID", help="Skip a reference ID; repeatable")
    parser.add_argument("--exclude-tag", action="append", default=[], metavar="TAG", help="Exclude records matching tag/text; repeatable")
    parser.add_argument("--no-cute", action="store_true", help="Exclude cute/cosplay tags (bunny/cat ears, sailor suit, twin tails, etc.)")
    parser.add_argument("--role", choices=ROLES, help="Draw only the requested reference role")
    parser.add_argument("--anchor", metavar="P_ID", help="Prefer a different composition when supplementing")
    parser.add_argument("--limit", type=int, help="Number for a targeted draw; without --role uses 主姿态与穿搭参考")
    args = parser.parse_args()

    records = json.loads((ROOT / "assets/references/manifest.json").read_text(encoding="utf-8"))
    excluded_tags = list(args.exclude_tag)
    if args.no_cute:
        excluded_tags.extend(CUTE_KEYWORDS)

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    targeted = args.role is not None or args.anchor is not None or args.limit is not None
    role = args.role or "主姿态与穿搭参考"
    limit = args.limit if args.limit is not None else 1
    try:
        if targeted:
            picks = draw(records, rng, args.exclude, excluded_tags, role=role, anchor=args.anchor, limit=limit)
        else:
            picks = draw_group(records, rng, args.exclude, excluded_tags)
    except ValueError as exc:
        parser.error(str(exc))

    picked_roles = {pick["role"] for pick in picks}
    expected_roles = (role,) if targeted else GROUP_ROLES
    expected_count = limit if targeted else len(GROUP_ROLES)
    status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    first_step = ("逐张打开返回的 file，核对指定职责和已有的画面锁定项。" if targeted else
                  "逐张打开整组 file，看完再定画面中心。参考顺序只表示分工。")
    print(
        json.dumps(
            {
                "seed": seed,
                "mode": args.mode,
                "reference_status": status,
                "no_cute": args.no_cute,
                "missing_roles": [role for role in expected_roles if role not in picked_roles],
                "next_steps": [
                    first_step,
                    "每张留用图写出实际改变的设计决定。用 --role 补职责，--exclude 跳过已看图。",
                    "场景、造型、姿态、机位和光色共同定案。库图供视觉分析；生成附件按用户授权使用。",
                ],
                "references": picks,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
