"""Draw real library references for briefs; the agent must inspect the actual image files.

Run from the skill root:
    python3 scripts/draw_refs.py --group --brief --avoid-recent 3
    python3 scripts/draw_refs.py --group --brief --vibe 韩系 --query 针织 --avoid-recent 3
    python3 scripts/draw_refs.py --seed 7
    python3 scripts/draw_refs.py --role 造型参考 --anchor R12 --exclude R40

Use to explore a direction or fill a named reference gap. Library images are for
analysis only and are never uploaded to the image generator.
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


def record_text(record):
    parts = [record.get("title", ""), record.get("id", "")]
    for facet in record["visual"]["facets"].values():
        if facet.get("evidence") == "not_visible":
            continue
        parts.extend(facet.get("tags", ()))
        parts.append(facet.get("observation", ""))
    editorial = record.get("visual", {}).get("editorial") or {}
    parts.extend(editorial.get("vibe", ()))
    parts.extend(editorial.get("hook", ()))
    if editorial.get("palette_family"):
        parts.append(editorial["palette_family"])
    return " ".join(str(p) for p in parts).casefold()


def query_score(record, query_terms):
    if not query_terms:
        return 0
    haystack = record_text(record)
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


def describe(record, role, *, brief=False):
    facets = record["visual"]["facets"]
    item = {
        "role": role,
        "role_note": "仅作首轮抽样栏位，不做最终参考分工；必须亲眼打开 file 原图，按最抓人的视觉强项重分工（1主母版+2~3副参考）。",
        "id": record["id"],
        "title": record["title"],
        "file": str((ROOT / record["file"]).resolve()),
        "borrow": "先开原图看像素：选1张做主母版继承其光比×距离×情绪化学反应，再从2~3张副参考提炼剪裁穿法、微配饰呼应与进行时神态，禁止8张平均拼贴",
    }
    if not brief:
        item["observations"] = {
            name: facets[name]["observation"] for name in facets
            if facets[name]["evidence"] != "not_visible"
        }
        item["transferable_mechanism"] = record["visual"]["transferable_mechanism"]
        item["limitations"] = record["visual"]["limitations"]
    else:
        item["inspection_mandate"] = "已启用防剧透模式（--brief）：未输出文字观察，请必须用看图工具打开 file 原图提取剪裁几何、穿法失衡、配饰呼应与真实光比。"
    if record["visual"].get("editorial"):
        item["editorial"] = record["visual"]["editorial"]
    return item


def draw(records, rng, exclude=(), scenes=(), *, role="主参考", anchor=None, limit=1,
         vibes=(), hooks=(), palette="", query="", soft_editorial=False,
         rotate_vibes=(), brief=False):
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
    query_terms = [t.casefold() for t in re.split(r"[\s,，、;；]+", str(query).strip()) if t]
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
        pool = list(base_pool)
        rng.shuffle(pool)

    if query_terms:
        if soft_editorial:
            pool.sort(key=lambda row: -query_score(row, query_terms))
        else:
            filtered = [row for row in pool if query_score(row, query_terms) == len(query_terms)]
            pool = filtered

    if rotate_vibes and not vibes:
        fresh = [row for row in pool if not has_overused_vibe(row, rotate_vibes)]
        stale = [row for row in pool if has_overused_vibe(row, rotate_vibes)]
        if len(fresh) >= limit:
            pool = fresh + stale

    anchor_scene = scene_class(anchor_record) if anchor_record else None
    if anchor_scene and role != "主参考":
        pool.sort(key=lambda row: scene_class(row) != anchor_scene)
    return [describe(row, role, brief=brief) for row in pool[:limit]]


def draw_group(records, rng, exclude=(), scenes=(), *, vibes=(), hooks=(), palette="",
               query="", rotate_vibes=(), brief=False):
    used = set(exclude)
    picks = []
    for role in GROUP_FACETS:
        role_scenes = scenes if role == "场景参考" else ()
        selected = draw(
            records, rng, used, scenes=role_scenes, role=role,
            vibes=vibes, hooks=hooks, palette=palette, query=query,
            soft_editorial=True, rotate_vibes=rotate_vibes, brief=brief,
        )
        picks.extend(selected)
        used.update(item["id"] for item in selected)
    return picks


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, help="Repeat a previous draw")
    parser.add_argument("--group", action="store_true",
                        help="Force full 8-facet orthogonal group draw (8 distinct images) even with filters")
    parser.add_argument("--brief", action="store_true",
                        help="Omit text observations so the agent must visually inspect original image files")
    parser.add_argument("--query", default="",
                        help="Soft-boost keyword(s) in group mode, or filter in targeted --role mode")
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
    targeted = (not args.group) and (args.role is not None or args.anchor is not None or args.limit is not None)
    role = args.role or "主参考"
    limit = args.limit if args.limit is not None else 1
    avoided_recent = history_memory.recent_excluded_refs(last=args.avoid_recent, path=args.history) if args.avoid_recent > 0 else []
    recent_vibes = []
    if args.avoid_recent > 0:
        for entry in history_memory.recent_entries(limit=min(args.avoid_recent, 2), path=args.history):
            for v in entry.get("vibes", ()):
                if v not in recent_vibes:
                    recent_vibes.append(v)
    rotate_vibes = {v.casefold() for v in recent_vibes[:2]}
    combined_exclude = list(args.exclude) + avoided_recent
    try:
        if targeted:
            picks = draw(
                records, rng, combined_exclude, scenes=args.scene, role=role,
                anchor=args.anchor, limit=limit,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
                query=args.query, brief=args.brief,
            )
        else:
            picks = draw_group(
                records, rng, combined_exclude, scenes=args.scene,
                vibes=args.vibe, hooks=args.hook, palette=args.palette,
                query=args.query, rotate_vibes=rotate_vibes, brief=args.brief,
            )
    except ValueError as exc:
        parser.error(str(exc))
    picked_roles = {pick["role"] for pick in picks}
    expected_roles = (role,) if targeted else tuple(GROUP_FACETS)
    missing_roles = [r for r in expected_roles if r not in picked_roles]
    expected_count = limit if targeted else len(GROUP_FACETS)
    status = "ready" if len(picks) == expected_count else "partial" if picks else "empty"
    first_step = ("逐张打开 file 原图，判断这张图最出彩的视觉微结构能否补足本次缺口。" if targeted else
                  "必须用看图工具逐张打开整组候选原图（至少开满 6–8 张），看完再定方案：选定 1 张『主母版灵魂锚点』完整继承其光比×构图距离×情绪张力的化学反应，再选 2–3 张高度相容的『副参考』补剪裁穿法、微配饰呼应与进行时动作，严禁把 8 张图平均揉成平庸缝合怪。")
    output = {
        "seed": seed,
        "reference_status": status,
        "selection_strategy": "1张主母版灵魂锚点(占65%光影×距离×核心张力) + 2~3张兼容副参考(占35%剪裁穿法/配饰呼应/微动作) -> 落盘 设计卡.json 并过 lint_prompt.py --strict --plan",
        "next_steps": [
            first_step,
            "看图抓精髓四刀：①剪裁几何与穿法失衡感（哪颗扣没扣/下摆弧度/露肤缝隙） ②3点微配饰成套呼应 ③进行时微失控神态 ④真实光比与压暗留白，禁止只抄品类大类名。",
            "写 Prompt 前先落盘 设计卡.json（含 candidates_opened>=6、hero_ref、support_refs>=2、四层色盘、唯一光影配方与每张不重复 hook），再用 lint_prompt.py --strict --plan 校验。",
            "库图只用于视觉分析；生成附件按用户授权只传角色身份/体态参考。",
        ],
        "missing_roles": missing_roles,
        "references": picks,
    }
    if avoided_recent:
        output["avoided_recent_refs"] = avoided_recent
    if recent_vibes:
        output["recent_vibes_to_rotate"] = recent_vibes
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
