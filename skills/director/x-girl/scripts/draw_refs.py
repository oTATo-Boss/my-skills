"""Draw real library references from x-girl for zero-input or fresh-direction briefs.

Run from the skill root:
    python3 scripts/draw_refs.py --mode 擦边 --no-cute
    python3 scripts/draw_refs.py --mode 擦边 --no-cute --seed 7
    python3 scripts/draw_refs.py --mode 擦边 --exclude P007 --exclude P008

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
        "只借同组第 2–3 张的姿势与机位变化（如坐姿、靠墙、低角度仰拍或对镜），保持同套穿搭与统一光影，不另起新场景",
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


def draw(records, rng, mode="擦边", exclude=(), excluded_tags=()):
    used = set(exclude)
    filtered = [
        r
        for r in records
        if r.get("mode") == mode
        and r["id"] not in used
        and not has_excluded_tag(r, excluded_tags)
    ]
    picks = []
    primary_comp = set()
    for role in ROLES:
        required = ROLES[role][0]
        pool = [r for r in filtered if r["id"] not in used and visible(r, required)]
        if role == "组内动作补充" and primary_comp:
            varied = [
                r
                for r in pool
                if not primary_comp.intersection(r["visual"]["facets"]["composition"]["tags"])
            ]
            if varied:
                pool = varied
        if not pool:
            if role == "主姿态与穿搭参考":
                raise ValueError("No eligible primary reference; relax --exclude or --exclude-tag")
            continue
        chosen = rng.choice(pool)
        used.add(chosen["id"])
        if role == "主姿态与穿搭参考":
            primary_comp = set(chosen["visual"]["facets"]["composition"]["tags"])
        picks.append(describe(chosen, role))
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=("擦边", "露点"), default="擦边", help="Reference mode (default: 擦边)")
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--exclude", action="append", default=[], metavar="P_ID", help="Skip a reference ID; repeatable")
    parser.add_argument("--exclude-tag", action="append", default=[], metavar="TAG", help="Exclude records matching tag/text; repeatable")
    parser.add_argument("--no-cute", action="store_true", help="Exclude cute/cosplay tags (bunny/cat ears, sailor suit, twin tails, etc.)")
    args = parser.parse_args()

    records = json.loads((ROOT / "assets/references/manifest.json").read_text(encoding="utf-8"))
    excluded_tags = list(args.exclude_tag)
    if args.no_cute:
        excluded_tags.extend(CUTE_KEYWORDS)

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    try:
        picks = draw(records, random.Random(seed), mode=args.mode, exclude=args.exclude, excluded_tags=excluded_tags)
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
                    "主参考不符合本次定位时，加 --exclude 该编号重抽，最多重抽两次。",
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
