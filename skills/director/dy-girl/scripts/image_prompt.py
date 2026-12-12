"""Lossless Markdown + JSON image prompts. No generation or network calls."""

import json
from pathlib import Path
import re

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
ROOT_KEY = "全链路视觉逆向工程配置"
MODES = ("前置自拍", "对镜自拍", "他拍", "固定支架", "后置自拍")
OBS_FIELDS = ("可见事实", "视觉作用", "关键关系", "适配取舍", "迁移设计", "验收特征")
MARKER = "## 5. JSON动作卡\n"
EMPTY = re.compile(r"待填|待补|待定|占位|TODO|同上|\{\{|\}\}|^参考图 / 文内设定$|^\.{2,}$")
NO_REFS = "本次无参考图，依据人物档案、任务设定与下方 JSON 生成。"


def schema():
    return json.loads((TEMPLATES / "mode_template.json").read_text(encoding="utf-8"))


def require_text(value, label):
    if not isinstance(value, str) or not value.strip() or EMPTY.search(value):
        raise ValueError(f"{label} 需填写完整，不能留空或保留占位符")
    return value


def observation(row, rid):
    if not isinstance(row, dict) or set(row) != set(OBS_FIELDS):
        raise ValueError(f"{rid} 缺少六项反推记录，请按参考图学习说明补齐")
    for key in OBS_FIELDS:
        require_text(row[key], f"{rid}.{key}")
    if len(set(row.values())) != len(row):
        raise ValueError(f"{rid} 反推各项不可重复")
    return row["可见事实"]


def validate_fields(value, template, path="action_json"):
    if isinstance(template, dict):
        if not isinstance(value, dict) or set(value) != set(template):
            keys = set(value) if isinstance(value, dict) else set()
            raise ValueError(f"{path} 字段不符：{sorted(set(template) ^ keys)}")
        for key, child in template.items():
            validate_fields(value[key], child, f"{path}.{key}")
    elif isinstance(template, list):
        if not isinstance(value, list) or not set(template).issubset(value):
            raise ValueError(f"{path} 需保留原禁止项")
        for item in value:
            require_text(item, path)
    else:
        require_text(value, path)


def field_values(node, path=()):
    """Keep only authored text, excluding field names and negative constraints."""
    if isinstance(node, dict):
        for key, child in node.items():
            if key != "禁止项":
                yield from field_values(child, path + (key,))
    elif isinstance(node, str):
        yield path, node


DEFAULTS = {path: text for path, text in field_values(schema()) if text}


def values(node):
    return (value for _, value in field_values(node))


def quote_path(node, quote):
    if isinstance(quote, str) and quote.strip():
        return next(
            (
                path
                for path, value in field_values(node)
                if quote in value and quote not in DEFAULTS.get(path, "")
            ),
            None,
        )


def trace(plan):
    result = {}
    for shot in plan["shots"]:
        key = shot["id"]
        result[key] = {}
        for row in plan["contributions"]:
            quote = row["quote_in_prompt"]
            if isinstance(quote, dict):
                quote = quote[key]
            result[key][row["id"]] = quote_path(shot["action_json"], quote)
    return result


def validate_card(card, method=None):
    validate_fields(card, schema())
    body = card[ROOT_KEY]
    action = body["动态动作库"]
    capture = action["镜头语言"]["拍摄方式"]
    modes = [m for m in MODES if m in capture]
    if len(modes) != 1 or (method is not None and modes != [method]):
        raise ValueError("拍摄方式须与全组 shooting_mode 一致")
    if modes[0] != "他拍" and modes[0] not in action["执行指令"]:
        raise ValueError("固定正文第 3 节为他拍，须在执行指令明确本张实际拍法")
    return body


def contains(node, quote):
    return quote_path(node, quote) is not None


BRIEF = {"方向": "", "角色取舍": "", "候选": [], "选择理由": ""}
DIRECTION = ("主导图", "预期", "反差", "表达", "保留关系")
REVIEW = ("造型原句", "表现原句", "构图原句", "去掉后损失", "判定")


def normalized(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def check_notes(row, keys, label):
    if not isinstance(row, dict):
        raise ValueError(f"{label} 缺少记录，请使用 v6 设计卡")
    seen = set()
    for key in keys:
        value = normalized(require_text(row.get(key), f"{label}.{key}"))
        if not value or value in seen:
            raise ValueError(f"{label}.{key} 不可为空或复用另一项")
        seen.add(value)


def preflight(plan):
    """Check creative decisions without requiring a filled action card."""
    brief = plan.get("brief")
    check_notes(brief, ("方向", "角色取舍", "选择理由"), "brief")
    count = {"定向": (1,), "探索": (2, 3)}.get(brief["方向"])
    options = brief.get("候选")
    if not count or not isinstance(options, list) or len(options) not in count:
        raise ValueError("brief.候选：定向写一个方案，探索写两至三个方案，第一项为选中方案")
    options = [normalized(require_text(item, "候选")) for item in options]
    if not all(options) or len(set(options)) != len(options):
        raise ValueError("候选需要不同的设计")
    if len(normalized(require_text(plan.get("alluring_intent"), "创作目的"))) < 10:
        raise ValueError("创作目的须说明人物态度与吸引力来源")
    if not plan.get("shots"):
        raise ValueError("缺少逐张创作设计")
    for shot in plan["shots"]:
        key = shot["id"]
        direction = shot.get("direction")
        check_notes(direction, DIRECTION, key)
        if direction["主导图"] not in plan["candidates_opened"]:
            raise ValueError(f"{key}.主导图须属于本次六图")
        require_text(shot.get("hook"), f"{key}.hook")


def verify_review(plan, shot, body):
    key = shot["id"]
    action = body["动态动作库"]
    details = (action["整体视觉"], shot["quote_in_prompt"], shot["hook"], action["动作名称"])
    if normalized(plan["alluring_intent"]) in {normalized(item) for item in details}:
        raise ValueError(f"{key} 创作目的不能照抄整体视觉、主视觉摘句、钩子或动作名称")
    review = shot.get("review")
    check_notes(review, REVIEW, f"{key}.review")
    if review["判定"] != "通过":
        raise ValueError(f"{key}.判定要求退回修改，未通过不可交付")
    framing = body["角色位置与构图模块"]
    scopes = {
        "造型原句": [body["角色与服装"]["服装"], body["角色与服装"]["角色"]],
        "表现原句": [action["动作选项"]],
        "构图原句": [action["镜头语言"], framing["人物相对裁切"], framing["镜头相对人物与背景"], framing["景别与机位"]],
    }
    for field, nodes in scopes.items():
        quote = review[field]
        if len(normalized(quote)) < 6 or not any(contains(node, quote) for node in nodes):
            raise ValueError(f"{key}.{field} 须从对应动作卡字段逐字摘录至少六个有效字")


def render(plan, shot):
    if plan.get("shooting_mode") not in MODES or "slots" in shot:
        raise ValueError("图片须指定 shooting_mode 并使用完整 action_json")
    card = shot["action_json"]
    body = validate_card(card, plan["shooting_mode"])
    action = body["动态动作库"]
    pair = shot["pose_camera"]
    if not isinstance(pair, dict) or pair.get("ref") not in plan["candidates_opened"]:
        raise ValueError("动作与机位须同源")
    if not contains(action["动作选项"]["人物动作骨架"], pair["pose_quote"]):
        raise ValueError("pose_quote 必须摘自人物动作骨架")
    camera = body["角色位置与构图模块"]
    if not any(
        contains(node, pair["camera_quote"])
        for node in (
            action["镜头语言"],
            camera["景别与机位"],
            camera["人物相对裁切"],
            camera["镜头相对人物与背景"],
        )
    ):
        raise ValueError("camera_quote 必须摘自镜头、机位或裁切")
    if not contains(body, shot["quote_in_prompt"]):
        raise ValueError("主视觉原句须出自动作卡")
    verify_review(plan, shot, body)
    rules = plan["reference_rules"]
    profile = plan["profile_prompt"]
    if not isinstance(rules, list) or not isinstance(profile, str):
        raise ValueError("reference_rules 须为有序列表，profile_prompt 须为文字")
    identity_refs = plan.get("identity_refs")
    if identity_refs is not None and (
        not isinstance(identity_refs, list)
        or any(type(i) is not int or not 1 <= i <= len(rules) for i in identity_refs)
        or len(identity_refs) != len(set(identity_refs))
    ):
        raise ValueError("identity_refs 必须是角色参考图在 reference_rules 中的编号，从 1 开始且不重复")
    if rules and identity_refs != [] and not profile.strip():
        raise ValueError("人物档案为空：请看角色参考图提炼可见特征。仅有非身份素材时标明 identity_refs=[]")
    authored = "\n".join(values(card))
    if re.search(
        r"/Users/|/private/var/|\.reference-session|assets/references|图库|(?<![A-Za-z])D\d{3,}(?![0-9])|观察\.json|设计卡\.json",
        authored,
    ):
        raise ValueError("动作卡不能包含图库编号、文件路径或内部记录")
    indexes = {int(n) for n in re.findall(r"(?<!构)图\s*(\d+)", authored)}
    if not indexes.issubset(range(1, len(rules) + 1)):
        raise ValueError("动作卡引用了未提供的用户附件")
    refs = "\n".join(f"图{i}：{require_text(r, '参考职责')}" for i, r in enumerate(rules, 1))
    fields = {
        "RATIO": "9:16",
        "REFERENCE_RULES": refs or NO_REFS,
        "PROFILE_PROMPT": profile,
        "ACTION_JSON": json.dumps(card, ensure_ascii=False, indent=2, allow_nan=False),
    }
    template = (TEMPLATES / "prompt_template.md").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: fields[m[1]], template).rstrip()


def read_document(text):
    header, marker, payload = text.rpartition(MARKER)
    template = (TEMPLATES / "prompt_template.md").read_text(encoding="utf-8")
    fixed = template.split(MARKER)[0].replace("{{RATIO}}", "9:16")
    start, rest = fixed.split("{{REFERENCE_RULES}}")
    middle, end = rest.split("{{PROFILE_PROMPT}}")
    if not marker or not header.startswith(start) or not header.endswith(end) or middle not in header:
        raise ValueError("请交付含固定正文与完整 JSON 动作卡的 9:16 Markdown")
    return validate_card(json.loads(payload))


def visual_changes(body):
    action = body["动态动作库"]
    framing = body["角色位置与构图模块"]
    return [
        action["动作名称"],
        action["动作选项"]["人物动作骨架"],
        action["动作选项"]["人物表情神态"],
        action["镜头语言"],
        framing["人物相对裁切"],
        framing["镜头相对人物与背景"],
    ]
