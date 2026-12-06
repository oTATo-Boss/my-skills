"""Standalone curated reference selector for dy-girl's own visual library (assets/references/).

Run from the skill root:
    python3 scripts/pick_refs.py
    python3 scripts/pick_refs.py --query 针织 --limit 8
    python3 scripts/pick_refs.py --pool dark_indoor --query 镜 --limit 10
    python3 scripts/pick_refs.py --show D001 D150

Library images are for visual analysis only and are never uploaded to the image generator.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import history_memory  # noqa: E402

MANIFEST = ROOT / "assets" / "references" / "manifest.json"
POOL_KEYS = {"dark_indoor": "scene_atmosphere_candidates", "pose_styling": "pose_styling_candidates"}
EDITORIAL_VOCABS = ("vibe", "hook", "palette")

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

ROLES = {
    "环境参考": (("scene", "background"), "借真实空间、支撑位置或背景层次"),
    "造型参考": (("styling",), "借能突出人物的妆发、剪裁、配色或材质关系"),
    "姿态表情参考": (("pose", "expression"), "借重心、视线、表情与相应的拍摄角度"),
    "光影质感参考": (("lighting", "finish"), "借现场光的落点、人物背景明暗或手机成像质感"),
}


def record_text(record):
    parts = [record.get("title", ""), record.get("id", "")]
    for facet in record["visual"]["facets"].values():
        parts.extend(facet.get("tags", []))
        parts.append(facet.get("observation", ""))
    editorial = record["visual"].get("editorial") or {}
    parts.extend(editorial.get("vibe", ()))
    parts.extend(editorial.get("hook", ()))
    if editorial.get("palette_family"):
        parts.append(editorial["palette_family"])
    return " ".join(str(p) for p in parts)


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


def format_item(r):
    facets = r["visual"]["facets"]
    item = {
        "id": r["id"],
        "pool": r.get("pool", ""),
        "title": r["title"],
        "file": str((ROOT / r["file"]).resolve()),
        "scene": facets["scene"]["observation"],
        "background": facets["background"]["observation"],
        "lighting": facets["lighting"]["observation"],
        "finish": facets["finish"]["observation"],
        "styling": facets["styling"]["observation"],
        "pose": facets["pose"]["observation"],
        "composition": facets["composition"]["observation"],
        "expression": facets["expression"]["observation"],
    }
    if r["visual"].get("editorial"):
        item["editorial"] = r["visual"]["editorial"]
    return item


def select_pool(records, pool_name, rng, limit, exclude, query, role=None, *,
                vibes=(), hooks=(), palette="", soft_editorial=False):
    used = set(exclude)
    required = ()
    if role:
        required = (GROUP_FACETS[role],) if role in GROUP_FACETS else ROLES[role][0]
    base_pool = []
    for r in records:
        record_pool = r.get("pool")
        if r["id"] in used or record_pool not in POOL_KEYS or pool_name not in ("all", record_pool):
            continue
        if query and query not in record_text(r):
            continue
        facets = r["visual"]["facets"]
        if any(facets[name]["evidence"] == "not_visible" for name in required):
            continue
        base_pool.append(r)
    has_editorial = bool(vibes or hooks or palette)
    if has_editorial:
        matched = [r for r in base_pool if matches_editorial(r, vibes=vibes, hooks=hooks, palette=palette)]
        if soft_editorial and len(matched) < limit:
            rest = [r for r in base_pool if r not in matched]
            rng.shuffle(matched)
            rng.shuffle(rest)
            pool = matched + rest
        else:
            rng.shuffle(matched)
            pool = matched
    else:
        pool = base_pool
        rng.shuffle(pool)
    picks = [format_item(r) for r in pool[:limit]]
    if role:
        for pick in picks:
            pick.update(
                role=role,
                role_note="仅作首轮随机抽样栏位，不做最终参考分工；开图后请按该图最出彩的强项自主决定学什么，可换维度、身兼多维、淘汰或延伸。",
                borrow="先看原图再定：优先提炼这张图最出彩的视觉强项作灵感与信息源，允许换维度或在其基础上延伸，不强制按抽样栏位照搬",
            )
    return picks


def draw_group(records, rng, exclude, *, vibes=(), hooks=(), palette=""):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        selected = select_pool(
            records, "all", rng, 1, used, "", role,
            vibes=vibes, hooks=hooks, palette=palette, soft_editorial=True,
        )
        picks.extend(selected)
        used.update(pick["id"] for pick in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--query", default="", help="Optional keyword filter (e.g. 针织, 对镜, 眼镜, 丝袜)")
    parser.add_argument("--vibe", action="append", default=[], help="Filter/prefer editorial vibe keyword; repeatable")
    parser.add_argument("--hook", action="append", default=[], help="Filter/prefer visual hook keyword; repeatable")
    parser.add_argument("--palette", default="", help="Filter/prefer palette family keyword")
    parser.add_argument("--vocabulary", choices=EDITORIAL_VOCABS, help="List actual vibe/hook/palette tags in library")
    parser.add_argument("--pool", choices=("all", *POOL_KEYS), default="all",
                        help="Select from both pools or a specific pool")
    parser.add_argument("--role", choices=(*ROLES, *GROUP_FACETS), help="Draw only the requested reference role")
    parser.add_argument("--limit", type=int, help="Number per pool, or total for the requested --role")
    parser.add_argument("--seed", type=int, help="Optional random seed for reproducibility")
    parser.add_argument("--exclude", action="append", default=[], metavar="D_ID", help="Skip reference ID; repeatable")
    parser.add_argument("--avoid-recent", type=int, default=0, metavar="N",
                        help="Auto-exclude references used in the last N recorded shoots from global history")
    parser.add_argument("--history", default=None, help="Override global history JSON path for --avoid-recent")
    parser.add_argument("--show", nargs="+", metavar="D_ID", help="Show specific reference IDs directly")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")

    records = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.vocabulary:
        if args.vocabulary in ("vibe", "hook"):
            counter = Counter(tag for row in records
                              for tag in (row["visual"].get("editorial") or {}).get(args.vocabulary, ()))
        else:
            counter = Counter((row["visual"].get("editorial") or {}).get("palette_family", "")
                              for row in records
                              if (row["visual"].get("editorial") or {}).get("palette_family"))
        print(json.dumps(dict(counter.most_common()), ensure_ascii=False, indent=2))
        return

    if args.show:
        wanted = set(args.show)
        found = [format_item(r) for r in records if r["id"] in wanted]
        print(json.dumps({"references": found}, ensure_ascii=False, indent=2))
        return

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    avoided_recent = history_memory.recent_excluded_refs(last=args.avoid_recent, path=args.history) if args.avoid_recent > 0 else []
    combined_exclude = list(args.exclude) + avoided_recent
    group = not (args.query or args.role or args.pool != "all" or args.limit is not None)
    first_step = ("逐张打开整组候选原图，看完再确定画面目标、取舍和组合。比较每张图最出彩的可见关系，允许换维度、一图多用、同一维度组合多张或淘汰不合拍的图，再按实际缺口补图。" if group else
                  "打开返回的实图，判断这张图最出彩的强项能否补足本次画面目标，也允许改用到更合适的维度。")
    out = {
        "seed": seed,
        "query": args.query,
        "library_size": len(records),
        "next_steps": [
            first_step,
            "把留用参考当灵感与信息源：提炼它最抓人的机制后可结合角色主动延伸，绝不为了迁就抽样栏位去借一张图最平庸的维度。",
            "每张留用图都要改变或延伸出一个可见的设计决定；弱图直接淘汰，按 --role、--vibe、--hook 或 --query 补图，用 --exclude 跳过已看图。",
            "看图时先拆解「这张图靠什么一眼让人停住」，再把留用强项协调进同一个自洽画面。",
            "库图只用于分析，绝不上传给生图工具。",
        ],
    }
    if avoided_recent:
        out["avoided_recent_refs"] = avoided_recent
    pools = {key: [] for pool, key in POOL_KEYS.items() if args.pool in ("all", pool)}
    limit = 1 if args.limit is None else args.limit
    if group:
        picks = draw_group(records, rng, combined_exclude, vibes=args.vibe, hooks=args.hook, palette=args.palette)
    elif args.role:
        picks = select_pool(
            records, args.pool, rng, limit, combined_exclude, args.query, args.role,
            vibes=args.vibe, hooks=args.hook, palette=args.palette,
        )
    else:
        pool_picks = [
            select_pool(
                records, pool, rng, limit, combined_exclude, args.query,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
            )
            for pool, key in POOL_KEYS.items() if key in pools
        ]
        if args.limit is None:
            nonempty = [items for items in pool_picks if items]
            picks = rng.choice(nonempty) if nonempty else []
        else:
            picks = [pick for items in pool_picks for pick in items]
    for pick in picks:
        pools[POOL_KEYS[pick["pool"]]].append(pick)
    picked_roles = {pick.get("role") for pick in picks}
    if group:
        expected_roles = tuple(GROUP_FACETS)
        expected_count = len(expected_roles)
    else:
        expected_roles = (args.role,) if args.role and limit else ()
        expected_count = limit * len(pools) if args.limit is not None and not args.role else limit
    if expected_count == 0:
        status = "skipped"
    else:
        status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    out["reference_status"] = status
    out["missing_roles"] = [role for role in expected_roles if role not in picked_roles]
    out["references"] = picks
    out.update(pools)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
