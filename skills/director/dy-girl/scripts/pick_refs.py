"""Standalone curated reference selector for dy-girl's own visual library (assets/references/).

Run from the skill root:
    python3 scripts/pick_refs.py --group --brief --avoid-recent 3
    python3 scripts/pick_refs.py --group --brief --query 针织 --vibe 御姐 --avoid-recent 3
    python3 scripts/pick_refs.py --pool dark_indoor --query 镜 --limit 10
    python3 scripts/pick_refs.py --show D054 D386

Library images are for visual analysis only and are never uploaded to the image generator.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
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
    "场景与环境": ("scene", "background", "lighting"),
    "服装": ("clothing",),
    "妆造": ("grooming",),
    "表情与眼神": ("gaze",),
    "动作姿态与机位构图": ("pose", "composition"),
    "后期与滤镜": ("post",),
}

# Keep explicit lookups from earlier versions available without adding group slots.
ROLES = {
    "环境参考": ("scene", "background"), "场景参考": ("scene",), "背景参考": ("background",),
    "造型参考": ("styling",), "妆造参考": ("grooming",), "服装参考": ("clothing",),
    "姿态表情参考": ("pose", "expression"), "表情参考": ("expression",),
    "动作参考": ("pose", "composition"), "构图参考": ("pose", "composition"),
    "光影质感参考": ("lighting", "finish"), "光影参考": ("lighting",), "质感参考": ("finish",),
}


def observation(record, key):
    visual = record["visual"]
    if key in {"expression", "gaze"} and not visual.get("frame", {}).get("eyes", True):
        return ""
    if key in visual["design_notes"]:
        return visual["design_notes"][key]
    facet = visual["facets"][key]
    if facet["evidence"] == "not_visible":
        return ""
    return facet["observation"]


def record_text(record):
    parts = [record.get("title", ""), record.get("id", ""), *record["visual"]["design_notes"].values()]
    for facet in record["visual"]["facets"].values():
        parts.extend(facet.get("tags", []))
        parts.append(facet.get("observation", ""))
    editorial = record["visual"].get("editorial") or {}
    parts.extend(editorial.get("vibe", ()))
    parts.extend(editorial.get("hook", ()))
    if editorial.get("palette_family"):
        parts.append(editorial["palette_family"])
    return " ".join(str(p) for p in parts)


def query_score(record, query_terms):
    if not query_terms:
        return 0
    haystack = record_text(record).casefold()
    return sum(1 for term in query_terms if term in haystack)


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


def has_overused_vibe(record, rotate_vibes):
    if not rotate_vibes:
        return False
    editorial = record.get("visual", {}).get("editorial") or {}
    rec_vibes = {v.casefold() for v in editorial.get("vibe", ())}
    return bool(rec_vibes.intersection(rotate_vibes))


def format_item(r, *, brief=False):
    facets = r["visual"]["facets"]
    item = {
        "id": r["id"],
        "pool": r.get("pool", ""),
        "title": r["title"],
        "file": str((ROOT / r["file"]).resolve()),
    }
    if not brief:
        item["design_observations"] = {role: [observation(r, key) for key in keys if observation(r, key)]
                                       for role, keys in GROUP_FACETS.items()}
        item.update({
            "scene": facets["scene"]["observation"],
            "background": facets["background"]["observation"],
            "lighting": facets["lighting"]["observation"],
            "finish": facets["finish"]["observation"],
            "styling": facets["styling"]["observation"],
            "pose": facets["pose"]["observation"],
            "composition": facets["composition"]["observation"],
            "expression": facets["expression"]["observation"],
        })
    else:
        item["inspection_mandate"] = "已启用防剧透模式（--brief）：未输出文字观察，亲看原图，分清可见内容和画外区域，找出真正支撑第一眼的关系。"
    if not brief and r["visual"].get("editorial"):
        item["editorial"] = r["visual"]["editorial"]
    return item


def select_pool(records, pool_name, rng, limit, exclude, query, role=None, *,
                vibes=(), hooks=(), palette="", soft_editorial=False,
                soft_query=False, rotate_vibes=(), brief=False):
    used = set(exclude)
    required = ()
    if role:
        required = GROUP_FACETS[role] if role in GROUP_FACETS else ROLES[role]
    query_terms = [t.casefold() for t in re.split(r"[\s,，、;；]+", str(query).strip()) if t]
    base_pool = []
    for r in records:
        record_pool = r.get("pool")
        if r["id"] in used or record_pool not in POOL_KEYS or pool_name not in ("all", record_pool):
            continue
        if query and not soft_query and query not in record_text(r):
            continue
        # All 168 curated references are eligible for every facet without S-tier bright-room bias.
        if any(not observation(r, key) for key in required):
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
        pool = list(base_pool)
        rng.shuffle(pool)

    if query_terms and soft_query:
        pool.sort(key=lambda r: -query_score(r, query_terms))

    if rotate_vibes and not vibes:
        fresh = [r for r in pool if not has_overused_vibe(r, rotate_vibes)]
        stale = [r for r in pool if has_overused_vibe(r, rotate_vibes)]
        if len(fresh) >= limit:
            pool = fresh + stale

    picks = [format_item(r, brief=brief) for r in pool[:limit]]
    if role:
        for pick in picks:
            pick.update(
                role=role,
                role_note="按此维度抽入。逐张看原图，写下可迁移的具体细节，也可跨维取材。",
                borrow="动作与机位从同一张图成套取用。现场光随空间设计，后期描述手机画面可见的处理。",
            )
    return picks


def draw_group(records, rng, exclude, *, vibes=(), hooks=(), palette="",
               query="", rotate_vibes=(), brief=False):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        selected = select_pool(
            records, "all", rng, 1, used, query, role,
            vibes=vibes, hooks=hooks, palette=palette, soft_editorial=True,
            soft_query=True, rotate_vibes=rotate_vibes, brief=brief,
        )
        picks.extend(selected)
        used.update(pick["id"] for pick in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--video", action="store_true", help="Keep video planning facets")
    parser.add_argument("--group", action="store_true",
                        help="Draw six distinct candidates even with --query/--limit")
    parser.add_argument("--brief", action="store_true",
                        help="Omit text observations so the agent must open original image files via vision tools")
    parser.add_argument("--query", default="", help="Optional keyword filter/boost (e.g. 针织, 对镜, 眼镜, 丝袜)")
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
        found = [format_item(r, brief=args.brief) for r in records if r["id"] in wanted]
        print(json.dumps({"references": found}, ensure_ascii=False, indent=2))
        return

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    avoided_recent = history_memory.recent_excluded_refs(last=args.avoid_recent, path=args.history) if args.avoid_recent > 0 else []
    recent_vibes = []
    if args.avoid_recent > 0:
        for entry in history_memory.recent_entries(limit=min(args.avoid_recent, 2), path=args.history):
            for v in entry.get("vibes", ()):
                if v not in recent_vibes:
                    recent_vibes.append(v)
    rotate_vibes = {v.casefold() for v in recent_vibes[:2]}
    combined_exclude = list(args.exclude) + avoided_recent

    if args.group and (args.role or args.pool != "all"):
        parser.error("--group selects six images across both pools; omit --role and --pool")
    group = args.group or not (args.role or args.pool != "all" or args.limit is not None)
    first_step = ("逐张打开原图，先看全幅与局部，解释好看在哪里，再决定取材。"
                  if group else "打开返回的原图，分析所需细节。")
    out = {
        "seed": seed,
        "query": args.query,
        "library_size": len(records),
        "selection_strategy": ("按视频执行卡选择相容参考。" if args.video else "先逐图赏析再取材，不给图片预分工。动作与机位同源。"),
        "next_steps": [
            first_step,
            "正式任务使用 compile_prompt.py draw 创建会话，按执行卡记录原图观察并解锁。",
            "库图只用于分析，绝不上传给生图或生视频工具。提交前用 compile_prompt.py compile_and_lint --session 任务目录 核对，并为每个实际附件传 --attachment。",
        ],
    }
    if avoided_recent:
        out["avoided_recent_refs"] = avoided_recent
    if recent_vibes:
        out["recent_vibes_to_rotate"] = recent_vibes
    pools = {key: [] for pool, key in POOL_KEYS.items() if args.pool in ("all", pool)}
    limit = 1 if args.limit is None else args.limit
    if group and not args.video:
        picks = select_pool(records, "all", rng, 6, combined_exclude, args.query,
                            vibes=args.vibe, hooks=args.hook, palette=args.palette, soft_editorial=True,
                            soft_query=True, rotate_vibes=rotate_vibes, brief=True)
    elif group:
        picks = draw_group(
            records, rng, combined_exclude,
            vibes=args.vibe, hooks=args.hook, palette=args.palette,
            query=args.query, rotate_vibes=rotate_vibes, brief=args.brief,
        )
    elif args.role:
        picks = select_pool(
            records, args.pool, rng, limit, combined_exclude, args.query, args.role,
            vibes=args.vibe, hooks=args.hook, palette=args.palette, brief=args.brief,
        )
    else:
        pool_picks = [
            select_pool(
                records, pool, rng, limit, combined_exclude, args.query,
                vibes=args.vibe, hooks=args.hook, palette=args.palette, brief=args.brief,
            )
            for pool, key in POOL_KEYS.items() if key in pools
        ]
        picks = [pick for items in pool_picks for pick in items]
    for pick in picks:
        pools[POOL_KEYS[pick["pool"]]].append(pick)
    picked_roles = {pick.get("role") for pick in picks}
    if group:
        expected_roles = tuple(GROUP_FACETS) if args.video else ()
        expected_count = 6
    else:
        expected_roles = (args.role,) if args.role and limit else ()
        expected_count = limit * len(pools) if not args.role else limit
    if expected_count == 0:
        status = "skipped"
    else:
        status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    out["reference_status"] = status
    out["missing_roles"] = [r for r in expected_roles if r not in picked_roles]
    out["references"] = picks
    out.update(pools)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
