"""Standalone curated reference selector for dy-girl's own visual library (assets/references/).

Run from the skill root:
    python3 scripts/pick_refs.py
    python3 scripts/pick_refs.py --query 针织 --limit 8
    python3 scripts/pick_refs.py --pool dark_indoor --query 镜 --limit 10
    python3 scripts/pick_refs.py --show D001 D150

Library images are for visual analysis only and are never uploaded to the image generator.
"""
import argparse
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets" / "references" / "manifest.json"

DARK_HINTS = ("暗", "夜", "黑", "镜", "射灯", "直闪", "闪光", "走廊", "衣帽", "电梯", "石")
SELFIE_HINTS = ("对镜", "自拍", "低位", "仰拍", "俯拍", "广角")


def record_text(record):
    parts = [record.get("title", ""), record.get("id", "")]
    for facet in record["visual"]["facets"].values():
        parts.extend(facet.get("tags", []))
        parts.append(facet.get("observation", ""))
    return " ".join(str(p) for p in parts)


def format_item(r):
    facets = r["visual"]["facets"]
    return {
        "id": r["id"],
        "pool": r.get("pool", ""),
        "title": r["title"],
        "file": str((ROOT / r["file"]).resolve()),
        "scene": facets["scene"]["observation"],
        "lighting": facets["lighting"]["observation"],
        "styling": facets["styling"]["observation"],
        "pose": facets["pose"]["observation"],
        "composition": facets["composition"]["observation"],
        "expression": facets["expression"]["observation"],
    }


def select_pool(records, pool_name, rng, limit, exclude, query):
    used = set(exclude)
    pool = []
    for r in records:
        if r["id"] in used or r.get("pool") != pool_name:
            continue
        text = record_text(r)
        if query and query not in text:
            continue
        pool.append(r)
    rng.shuffle(pool)
    return [format_item(r) for r in pool[:limit]]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--query", default="", help="Optional keyword filter (e.g. 针织, 对镜, 眼镜, 丝袜)")
    parser.add_argument("--pool", choices=("all", "dark_indoor", "pose_styling"), default="all",
                        help="Select from both pools or a specific pool")
    parser.add_argument("--limit", type=int, help="Explicit candidates per pool. Omit to fetch one next reference overall")
    parser.add_argument("--seed", type=int, help="Optional random seed for reproducibility")
    parser.add_argument("--exclude", action="append", default=[], metavar="D_ID", help="Skip reference ID; repeatable")
    parser.add_argument("--show", nargs="+", metavar="D_ID", help="Show specific reference IDs directly")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")

    records = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.show:
        wanted = set(args.show)
        found = [format_item(r) for r in records if r["id"] in wanted]
        print(json.dumps({"references": found}, ensure_ascii=False, indent=2))
        return

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    out = {
        "seed": seed,
        "query": args.query,
        "library_size": len(records),
        "next_steps": [
            "打开返回的实图，判断它是否支持本次画面目标。仍有缺口时用 --query 或 --pool 缩小范围，--exclude 跳过已看图。",
            "看图时先拆解「这张擦边图为什么会这么拍、它拿什么让人起反应」，再定下本组与逐张的勾人目的（单点或多点组合）。",
            "环境、光线与氛围顺着选中实图无损放大，穿搭、动作、机位与裁切 100% 服务于定下的勾人目的。",
            "库图只用于分析，绝不上传给生图工具。",
        ],
    }
    result_keys = {
        "dark_indoor": "scene_atmosphere_candidates",
        "pose_styling": "pose_styling_candidates",
    }
    pool_limit = 1 if args.limit is None else args.limit
    pools = {
        key: select_pool(records, pool, rng, pool_limit, args.exclude, args.query)
        for pool, key in result_keys.items() if args.pool in ("all", pool)
    }
    if args.limit is None:
        available = [key for key, images in pools.items() if images]
        selected = rng.choice(available) if available else None
        pools = {key: images if key == selected else [] for key, images in pools.items()}
    out.update(pools)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
