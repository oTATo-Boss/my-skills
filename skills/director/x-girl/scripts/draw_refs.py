"""Draw real library references from x-girl for briefs; inspect actual image files before designing.

Run from the skill root:
    python3 scripts/draw_refs.py --group --brief --avoid-recent 3
    python3 scripts/draw_refs.py --group --brief --vibe 暗黑 --query 丝袜 --avoid-recent 3
    python3 scripts/draw_refs.py --no-cute --seed 7
    python3 scripts/draw_refs.py --role 组内动作补充 --exclude P200

Library images are for analysis only and are never uploaded to the image generator.
"""
import argparse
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

REFERENCE_MODE = "露点"
ALL_TIERS = ("发", "卖", "要")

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


def query_score(record, query_terms):
    if not query_terms:
        return 0
    haystack = record_text(record).casefold()
    return sum(1 for term in query_terms if term in haystack)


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


def has_overused_vibe(record, rotate_vibes):
    if not rotate_vibes:
        return False
    editorial = record.get("visual", {}).get("editorial") or {}
    rec_vibes = {v.casefold() for v in editorial.get("vibe", ())}
    return bool(rec_vibes.intersection(rotate_vibes))


def describe(record, role, *, brief=False):
    facets = record["visual"]["facets"]
    item = {
        "role": role,
        "role_note": "仅作首轮抽样栏位，不做最终参考分工；必须用看图工具打开 file 原图，按 1张主母版灵魂锚点(65%) + 2~3张相容副参考(35%) 自主重分工。",
        "id": record["id"],
        "mode": record.get("mode", ""),
        "title": record["title"],
        "file": str((ROOT / record["file"]).resolve()),
        "borrow": "先开原图看像素：选1张做主母版继承其极近距离×光比×主动能量化学反应，再从2~3张副参考提炼细带蕾丝/丝袜勒肉边界、穿法半开合动作与原生手机微痕，严禁8张图平均拼贴",
    }
    if not brief:
        item["observations"] = {
            name: facets[name]["observation"]
            for name in facets
            if facets[name]["evidence"] != "not_visible"
        }
        item["transferable_mechanism"] = record["visual"]["transferable_mechanism"]
        item["limitations"] = record["visual"]["limitations"]
    else:
        item["inspection_mandate"] = "已启用防剧透模式（--brief）：未输出文字观察，必须用看图工具打开 file 原图提取极近侵入机位、细带/丝袜与冷白肌肤锐利边界、半开合进行时动作与真实光比。"
    if record["visual"].get("editorial"):
        item["editorial"] = record["visual"]["editorial"]
    return item


def draw(records, rng, exclude=(), excluded_tags=(), *,
         role="主姿态与穿搭参考", anchor=None, limit=1,
         vibes=(), hooks=(), palette="", query="", soft_editorial=False,
         rotate_vibes=(), brief=False):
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
    query_terms = [t.casefold() for t in re.split(r"[\s,，、;；]+", str(query).strip()) if t]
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
        pool = list(base_pool)
        rng.shuffle(pool)

    if query_terms:
        if soft_editorial:
            pool.sort(key=lambda row: -query_score(row, query_terms))
        else:
            pool = [row for row in pool if query_score(row, query_terms) == len(query_terms)]

    if rotate_vibes and not vibes:
        fresh = [row for row in pool if not has_overused_vibe(row, rotate_vibes)]
        stale = [row for row in pool if has_overused_vibe(row, rotate_vibes)]
        if len(fresh) >= limit:
            pool = fresh + stale

    if anchor_record and role == "组内动作补充":
        anchor_tags = set(anchor_record["visual"]["facets"]["composition"]["tags"])
        pool.sort(key=lambda row: bool(anchor_tags.intersection(row["visual"]["facets"]["composition"]["tags"])))
    return [describe(row, role, brief=brief) for row in pool[:limit]]


def draw_group(records, rng, exclude, excluded_tags, *, vibes=(), hooks=(), palette="",
               query="", rotate_vibes=(), brief=False):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        selected = draw(
            records, rng, used, excluded_tags, role=role,
            vibes=vibes, hooks=hooks, palette=palette, query=query,
            soft_editorial=True, rotate_vibes=rotate_vibes, brief=brief,
        )
        picks.extend(selected)
        used.update(pick["id"] for pick in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=(REFERENCE_MODE,), default=REFERENCE_MODE, help="Optional legacy spelling of the active reference pool")
    parser.add_argument("--group", action="store_true",
                        help="Force full 8-facet orthogonal group draw (8 distinct images) even with filters")
    parser.add_argument("--brief", action="store_true",
                        help="Omit text observations so the agent must inspect original image files via vision tools")
    parser.add_argument("--query", default="", help="Soft-boost keyword(s) in group mode, or filter in targeted --role mode")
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
    recent_vibes, recent_tiers = [], []
    if args.avoid_recent > 0:
        for entry in history_memory.recent_entries(limit=min(args.avoid_recent, 2), path=args.history):
            t = str(entry.get("tier", "")).strip()
            if t and t not in recent_tiers:
                recent_tiers.append(t)
            for v in entry.get("vibes", ()):
                if v not in recent_vibes:
                    recent_vibes.append(v)
    rotate_vibes = {v.casefold() for v in recent_vibes[:2]}
    suggested_tiers = [t for t in ALL_TIERS if t not in recent_tiers[:1]] or list(ALL_TIERS)
    combined_exclude = list(args.exclude) + avoided_recent

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    rng = random.Random(seed)
    targeted = (not args.group) and (args.role is not None or args.anchor is not None or args.limit is not None)
    role = args.role or "主姿态与穿搭参考"
    limit = args.limit if args.limit is not None else 1
    try:
        if targeted:
            picks = draw(
                records, rng, combined_exclude, excluded_tags, role=role,
                anchor=args.anchor, limit=limit,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
                query=args.query, brief=args.brief,
            )
        else:
            picks = draw_group(
                records, rng, combined_exclude, excluded_tags,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
                query=args.query, rotate_vibes=rotate_vibes, brief=args.brief,
            )
    except ValueError as exc:
        parser.error(str(exc))

    picked_roles = {pick["role"] for pick in picks}
    expected_roles = (role,) if targeted else tuple(GROUP_FACETS)
    expected_count = limit if targeted else len(GROUP_FACETS)
    status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    first_step = ("逐张打开返回的 file 原图，判断这张图最出彩的微结构能否补足本次缺口。" if targeted else
                  "必须用看图工具逐张打开整组候选原图（至少开满 6–8 张），看完再定方案：选定 1 张『主母版灵魂锚点』成套继承其半米内极近距离×物理光比×主动能量化学反应，再选 2–3 张相容『副参考』补细带蕾丝/丝袜勒肉边界、半开合进行时动作与原生手机指纹，严禁 8 图平均缝合。")
    payload = {
        "seed": seed,
        "mode": args.mode,
        "reference_status": status,
        "no_cute": args.no_cute,
        "selection_strategy": "1张主母版灵魂锚点(占65%距离压迫×光比×主动能量) + 2~3张相容副参考(占35%细带丝袜勒肉边界/半开合动作/手机指纹) -> 落盘 设计卡.json 并过 lint_prompt.py --strict --plan",
        "missing_roles": [r for r in expected_roles if r not in picked_roles],
        "next_steps": [
            first_step,
            f"防单调收敛提醒：发/卖/要三档平权轮换（本次优先考虑档位：{' / '.join(suggested_tiers)}），禁止每次都默认选『发 + 日常表里反差』。",
            "写 Prompt 前先落盘 设计卡.json（含 candidates_opened>=6、hero_ref、support_refs>=2、tier、vibe、四层色盘、唯一光影配方与每张不重复 hook），再用 lint_prompt.py --strict --plan 校验。",
            "库图只用于视觉分析；生成附件按用户授权使用。",
        ],
        "references": picks,
    }
    if avoided_recent:
        payload["avoided_recent_refs"] = avoided_recent
    if recent_vibes:
        payload["recent_vibes_to_rotate"] = recent_vibes
    if recent_tiers:
        payload["recent_tiers_to_rotate"] = recent_tiers
        payload["suggested_tiers"] = suggested_tiers
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
