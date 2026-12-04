"""Draw real library references from x-girl for zero-input or fresh-direction briefs.

Run from the skill root:
    python3 scripts/draw_refs.py --mode 擦边 --no-cute
    python3 scripts/draw_refs.py --mode 擦边 --no-cute --seed 7
    python3 scripts/draw_refs.py --role 组内动作补充 --anchor P007 --exclude P008

Library images are for analysis only and are never uploaded to the image generator.
"""
import argparse
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]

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
        "借她的擦边穿搭剪裁、身材重心、手机自拍／近距机位与视线张力；不硬抄原图老旧或发黄背景，光影与真实手机感由 xhs-girl 质感底子兜底",
    ),
    "组内动作补充": (
        ("pose", "composition"),
        ("pose", "composition", "expression"),
        "借有需要的分张姿势与机位变化（如坐姿、靠墙、低角度仰拍或对镜），保持同套穿搭与统一光影，不另起新场景",
    ),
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


def draw(records, rng, mode="擦边", exclude=(), excluded_tags=(), *,
         role="主姿态与穿搭参考", anchor=None, limit=1):
    if limit < 1:
        raise ValueError("--limit must be positive")
    used = set(exclude)
    anchor_record = next((row for row in records if row["id"] == anchor), None) if anchor else None
    if anchor and anchor_record is None:
        raise ValueError(f"Unknown anchor: {anchor}")
    if anchor_record:
        used.add(anchor)
    required = ROLES[role][0]
    pool = [
        row for row in records
        if row.get("mode") == mode and row["id"] not in used
        and not has_excluded_tag(row, excluded_tags) and visible(row, required)
    ]
    if not pool and role == "主姿态与穿搭参考":
        raise ValueError("No eligible primary reference; relax --exclude or --exclude-tag")
    rng.shuffle(pool)
    if anchor_record and role == "组内动作补充":
        anchor_tags = set(anchor_record["visual"]["facets"]["composition"]["tags"])
        pool.sort(key=lambda row: bool(anchor_tags.intersection(row["visual"]["facets"]["composition"]["tags"])))
    return [describe(row, role) for row in pool[:limit]]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=("擦边", "露点"), default="擦边", help="Reference mode (default: 擦边)")
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--exclude", action="append", default=[], metavar="P_ID", help="Skip a reference ID; repeatable")
    parser.add_argument("--exclude-tag", action="append", default=[], metavar="TAG", help="Exclude records matching tag/text; repeatable")
    parser.add_argument("--no-cute", action="store_true", help="Exclude cute/cosplay tags (bunny/cat ears, sailor suit, twin tails, etc.)")
    parser.add_argument("--role", choices=ROLES, default="主姿态与穿搭参考", help="Reference contribution to look for")
    parser.add_argument("--anchor", metavar="P_ID", help="Prefer a different composition when supplementing")
    parser.add_argument("--limit", type=int, default=1, help="Explicit number for this request")
    args = parser.parse_args()

    records = json.loads((ROOT / "assets/references/manifest.json").read_text(encoding="utf-8"))
    excluded_tags = list(args.exclude_tag)
    if args.no_cute:
        excluded_tags.extend(CUTE_KEYWORDS)

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    try:
        picks = draw(records, random.Random(seed), mode=args.mode, exclude=args.exclude,
                     excluded_tags=excluded_tags, role=args.role, anchor=args.anchor, limit=args.limit)
    except ValueError as exc:
        parser.error(str(exc))

    print(
        json.dumps(
            {
                "seed": seed,
                "mode": args.mode,
                "no_cute": args.no_cute,
                "next_steps": [
                    "用读图工具逐张打开下面每个 file，亲眼确认再使用；文字观察只帮助定位。",
                    "打开后先判断已有依据是否够用。需比较或补充动作时，用 --role 指定贡献，--anchor 关联主参考，--exclude 跳过已看图。",
                    "衣服颜色与材质顺着实图或 xhs-girl 审美底子自由变化，绝不锁死黑色蕾丝。",
                    "库图只用于分析，不上传给生图工具。",
                ],
                "references": picks,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
