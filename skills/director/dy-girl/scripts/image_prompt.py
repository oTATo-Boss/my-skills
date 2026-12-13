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
        raise ValueError("须在执行指令明确本张实际拍法")
    return body


def contains(node, quote):
    return quote_path(node, quote) is not None


BRIEF = {"方向": "探索", "用户限定": "", "角色取舍": "", "候选": [], "选择理由": ""}
LANDMARKS = ("造型落点", "姿态落点", "表现落点", "机位落点")
DIRECTION = ("造型图", "表现图", "主导图", "预期", "反差", "表达", "保留关系", *LANDMARKS)
REVIEW = ("造型原句", "轮廓原句", "表现原句", "构图原句", "去掉后损失", "判定")


def normalized(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def check_notes(row, keys, label):
    if not isinstance(row, dict):
        raise ValueError(f"{label} 缺少记录，请使用本次解锁的设计卡")
    seen = set()
    for key in keys:
        value = normalized(require_text(row.get(key), f"{label}.{key}"))
        if not value or value in seen:
            raise ValueError(f"{label}.{key} 不可为空或复用另一项")
        seen.add(value)


AXES = ("造型", "姿态", "交流")
VETOES = ("常规通勤", "装饰替代", "姿态机位丢失", "反差靠解释", "偏离图库",
          "身形不清", "表演被动", "氛围脱节", "仅有反差")

# Paths are relative to the original 98-field action card. Never add planning fields to it.
MOOD = "整体氛围与情绪传达"
ACT = "动态动作库"
OUTFIT = ("角色与服装", "服装")
POSE = (ACT, "动作选项", "人物动作骨架")
FACE = (ACT, "动作选项", "人物表情神态")
INTENT_PATHS = {
    "vibe": ("角色与服装", "角色", "气质与表情基调"),
    "alluring_intent": (MOOD, "直观视觉情绪"),
    "反差": (MOOD, "故事悬念与张力"),
    "hook": (ACT, "关键词"),
}
VISIBLE_PATHS = {
    "剪裁": [OUTFIT + (k,) for k in ("上装", "下装", "穿着状态")],
    "身形": [OUTFIT + ("版型与材质",), OUTFIT + ("穿着状态",), POSE + ("人体物理力学反馈",)],
    "动作": [POSE + (k,) for k in ("整体体位", "左手", "右手", "下肢", "上半身扭转", "下半身与臀部", "动态瞬间")],
    "神态": [FACE + (k,) for k in ("眼神控制", "嘴部细节", "神态气质")] + [POSE + ("头部",)],
    "氛围": [("光影与色彩表现", k) for k in ("主要光源环境", "阴影特征")] + [(ACT, "光影目的")],
}


def new_brief():
    return dict(BRIEF, 候选=[
        dict(侧重=axis, 方案="", 同框依据="", **dict.fromkeys(VISIBLE_PATHS, ""), 否决项=None)
        for axis in AXES
    ])


def check_veto(row, label, selected=True):
    flags = row.get("否决项")
    if not isinstance(flags, list) or any(item not in VETOES for item in flags):
        raise ValueError(f"{label} 需逐项核实否决项，无命中时填写空数组")
    if selected and flags:
        raise ValueError(f"{label} 命中否决项 {flags}，请重新设计")


def check_options(brief, current=False):
    axes = {"探索": AXES, "定向": ("定向",)}.get(brief["方向"])
    options = brief.get("候选")
    if not axes or not isinstance(options, list) or len(options) != len(axes):
        raise ValueError("brief.候选：探索需造型、姿态、交流各一个方案，定向只写一个")
    limit = brief.get("用户限定", "")
    if current and brief["方向"] == "定向" and not limit:
        require_text(brief.get("测试方向"), "定向需要用户限定或本轮开发测试方向")
    if limit:
        require_text(limit, "用户限定")
        if brief["方向"] != "定向" or len(normalized(limit)) < (1 if current else 6):
            raise ValueError("用户限定仅记录明确的服装、露肤或构图要求，按定向处理")
    for index, option in enumerate(options):
        label = f"候选 {index + 1}"
        check_notes(option, ("侧重", "方案", "同框依据", *VISIBLE_PATHS), label)
        check_visible(option, label)
        if current:
            check_notes(option, ("展示范围", "主次关系", "覆盖方式"), label)
        if not current and not limit and not re.search(r"(?<![不未没遮])露(?:出)?[^，。；！、]{0,12}(?:肩|背|腰|腹|腿|锁骨|臂|颈|脐)", option["剪裁"]):
            raise ValueError(f"{label}.剪裁 须写明露肤边界，受用户服装或画框限制时记录用户限定")
        check_veto(option, label, selected=index == 0)
    if sorted(o["侧重"] for o in options) != sorted(axes):
        raise ValueError("候选侧重须覆盖对应方向")
    for key in ("方案", "同框依据"):
        if len({normalized(o[key]) for o in options}) != len(options):
            raise ValueError(f"候选{key}不能重复")

    if len(options) > 1:
        for key in VISIBLE_PATHS:
            if len({normalized(o[key]) for o in options}) == 1:
                raise ValueError(f"候选{key}完全相同，请比较不同的完整造型和表达")


def check_visible(look, label):
    for key in VISIBLE_PATHS:
        if len(normalized(require_text(look.get(key), f"{label}.{key}"))) < 6:
            raise ValueError(f"{label}.{key} 至少写六个有效字，说明画面中能看到什么")


def intended_phrases(plan, shot):
    """Preflight and final verification share the same shot-level routing."""
    winner = plan["brief"]["候选"][0]
    changes = shot.get("画面变化", {})
    if (not isinstance(changes, dict) or (shot["id"] == "P01" and changes)
            or set(changes) - {"动作", "身形", "神态", "氛围"}):
        raise ValueError(f'{shot["id"]}.画面变化 仅后续组图可调整身形、动作、神态与氛围')
    visible = {k: changes.get(k, winner[k]) for k in VISIBLE_PATHS}
    check_visible(visible, shot["id"])
    phrases = dict(vibe=plan["vibe"], alluring_intent=plan["alluring_intent"],
                   反差=shot["direction"]["反差"], hook=shot["hook"], **visible)
    check_notes(phrases, phrases.keys(), f'{shot["id"]} 成稿短句')
    return phrases


def verify_translation(plan, shot, body):
    paths = dict(VISIBLE_PATHS, **{k: [v] for k, v in INTENT_PATHS.items()})
    authored = dict(field_values(body))
    result = {}
    for key, phrase in intended_phrases(plan, shot).items():
        for path in paths[key]:
            if phrase in authored[path]:
                result[key] = list(path)
                break
        else:
            fields = "、".join(path[-1] for path in paths[key])
            raise ValueError(f'{shot["id"]}.{key} 未落实到 {fields}，请核对成稿或重新预检')
    return result


def check_roles(plan, shot):
    direction = shot.get("direction")
    label = f'{shot["id"]}.direction'
    check_notes(direction, DIRECTION[3:], label)
    for field in LANDMARKS:
        if len(normalized(direction[field])) < 6:
            raise ValueError(f"{label}.{field} 至少写六个有效字")
    pair = shot.get("pose_camera")
    if not isinstance(pair, dict):
        raise ValueError("缺少 pose_camera 动作与机位分工")
    leads = (direction.get("造型图"), pair.get("ref"), direction.get("表现图"))
    if plan.get("version") == 9:
        if any(r not in plan["candidates_opened"] for r in (*leads, direction.get("主导图"))):
            raise ValueError("主导关系及各落点必须取自当次六图")
        return leads
    if any(r not in plan["candidates_opened"] for r in leads) or len(set(leads)) != 3:
        raise ValueError(f"{label} 分工须来自三张不同的本轮原图，姿态和机位同源")
    if direction.get("主导图") not in leads:
        raise ValueError(f"{label}.主导图须属于造型、姿态机位或表现图")
    return leads


def preflight(plan):
    """Check creative decisions without requiring a filled action card."""
    brief = plan.get("brief")
    check_notes(brief, ("方向", "角色取舍", "选择理由"), "brief")
    check_options(brief, plan.get("version") == 9)
    if plan.get("shooting_mode") not in MODES:
        raise ValueError("预检前须填写 shooting_mode")
    if len(normalized(require_text(plan.get("alluring_intent"), "创作目的"))) < 10:
        raise ValueError("创作目的须说明人物态度与吸引力来源")
    if len(normalized(require_text(plan.get("vibe"), "vibe"))) < 4:
        raise ValueError("vibe 需写出人物的具体气质")
    if not plan.get("shots"):
        raise ValueError("缺少逐张创作设计")
    for shot in plan["shots"]:
        key = shot["id"]
        if plan.get("version") == 9:
            check_frame(plan, shot)
        check_roles(plan, shot)
        if len(normalized(require_text(shot.get("hook"), f"{key}.hook"))) < 6:
            raise ValueError(f"{key}.hook 需写出第一眼看见的关系")
        intended_phrases(plan, shot)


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
    check_veto(review, key)
    ids = plan["candidates_opened"]
    retention = shot.get("retention")
    if not isinstance(retention, dict) or set(retention) != set(ids):
        raise ValueError(f"{key}.retention 需逐图复核本轮六项价值")
    check_notes(retention, ids, f"{key}.retention")
    framing = body["角色位置与构图模块"]
    clothing = body["角色与服装"]["服装"]
    performance = action["动作选项"]["人物表情神态"]
    pose = action["动作选项"]["人物动作骨架"]
    scopes = {
        "造型原句": [clothing["上装"], clothing["下装"]],
        "轮廓原句": [clothing["版型与材质"], clothing["穿着状态"]],
        "表现原句": [performance, pose["头部"], pose["动态瞬间"]],
        "构图原句": [action["镜头语言"], framing["人物相对裁切"], framing["镜头相对人物与背景"], framing["景别与机位"]],
    }
    for field, nodes in scopes.items():
        quote = review[field]
        if len(normalized(quote)) < 6 or not any(contains(node, quote) for node in nodes):
            raise ValueError(f"{key}.{field} 须从对应动作卡字段逐字摘录至少六个有效字")

    # Bind each lead to its actual contribution, including per-shot quotes.
    style, movement, expression = check_roles(plan, shot)
    targets = {
        style: scopes["造型原句"] + scopes["轮廓原句"],
        movement: [pose],
        expression: scopes["表现原句"],
    }
    if shot["direction"]["机位落点"] not in shot["pose_camera"]["camera_quote"]:
        raise ValueError(f"{key} 机位落点未在 camera_quote 兑现")
    if plan.get("version") == 9:
        by_id = {row["id"]: row for row in plan["contributions"]}
        for rid, field, scope in zip((style, movement, expression), LANDMARKS,
                                    (scopes["造型原句"] + scopes["轮廓原句"], [pose], scopes["表现原句"] + [pose])):
            mark = shot["direction"][field]
            if not any(contains(node, mark) for node in scope):
                raise ValueError(f"{key} {rid} {field} 未兑现")
            quote = by_id[rid]["quote_in_prompt"]
            if isinstance(quote, dict):
                quote = quote[key]
            if (style, movement, expression).count(rid) == 1 and mark not in quote:
                raise ValueError(f"{key} {rid} 贡献与落点不一致")
        if shot["direction"]["姿态落点"] not in shot["pose_camera"]["pose_quote"]:
            raise ValueError("动作和机位原句必须成对核实")
        return
    fields = dict(zip(targets, LANDMARKS[:3], strict=True))
    for row in plan["contributions"]:
        rid = row["id"]
        if rid not in targets:
            continue
        quote = row.get("quote_in_prompt")
        if isinstance(quote, dict):
            quote = quote.get(key)
        if not any(contains(node, quote) for node in targets[rid]):
            raise ValueError(f"{key} 逐图贡献 {rid} 与造型、动作或表现分工不符")
        field = fields[rid]
        if shot["direction"][field] not in quote:
            raise ValueError(f"{key} {rid} 的{field}未在该图贡献原句兑现")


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
    if plan.get("version") == 9:
        check_frame(plan, shot, body)
    verify_review(plan, shot, body)
    verify_translation(plan, shot, body)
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
    if plan.get("version") == 9:
        template = mode_template(plan["shooting_mode"])
    return re.sub(r"\{\{(\w+)\}\}", lambda m: fields[m[1]], template).rstrip()


def read_document(text):
    header, marker, payload = text.rpartition(MARKER)
    template = (TEMPLATES / "prompt_template.md").read_text(encoding="utf-8")
    if marker:
        body = validate_card(json.loads(payload))
        mode = next(m for m in MODES if m in body[ACT]["镜头语言"]["拍摄方式"])
        for variant in (mode_template(mode), template):
            fixed = variant.split(MARKER)[0].replace("{{RATIO}}", "9:16")
            start, rest = fixed.split("{{REFERENCE_RULES}}")
            middle, end = rest.split("{{PROFILE_PROMPT}}")
            if header.startswith(start) and header.endswith(end) and middle in header[len(start):]:
                return body
    raise ValueError("请交付符合拍法的完整 Markdown 固定正文与 JSON 动作卡")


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


FRAME = ("可见性", "主视觉", "上界", "下界", "持机关系", "同源保留", "身份线索")
CAPTURE = {
    "前置自拍": "本人单手持手机前置镜头自拍，机身与握机手在画外，另一手自由。距离受臂长限制。",
    "后置自拍": "本人单手将手机后置镜头朝向自己，机身与握机手在画外，另一手自由。距离受臂长限制。",
    "固定支架": "手机固定在画外支架上，后置镜头定时拍摄。人物双手自由，视点固定。",
    "对镜自拍": "本人用手机后置镜头拍镜中倒影。画内可见同一部手机的背面和握机手，另一手自由。镜中左右、遮挡和距离遵守反射关系。",
}


def mode_template(mode):
    if mode not in MODES:
        raise ValueError("未知拍法")
    template = (TEMPLATES / "prompt_template.md").read_text(encoding="utf-8")
    if mode == "前置自拍":
        template = (template.replace("16 Pro Max 24mm 主摄", "16 Pro Max 前置镜头")
                    .replace("手机主摄正常视角", "手机前置正常视角")
                    .replace("后置主摄24–48mm等效焦段", "前置镜头的正常视野"))
    if mode == "固定支架":
        template = template.replace("轻微手持感、", "")
    start = template.index("## 3.")
    end = template.index("## 4.")
    _, content = template[start:end].split("\n", 1)
    if mode != "他拍":
        content = CAPTURE[mode] + content[content.index("机位以"):]
    content = re.sub("机位以[^。]+。", "视点高低、取景范围与动作依照下方动作卡。", content)
    return template[:start] + f"## 3. {mode}拍摄规则\n" + content + template[end:]


def check_frame(plan, shot, body=None):
    f = shot.get("frame")
    check_notes(f, FRAME, "frame")
    if f["可见性"] not in {"露脸", "局部", "不露脸"}:
        raise ValueError("可见性须为露脸、局部或不露脸")
    if len(normalized(f["主视觉"])) < 6:
        raise ValueError("主视觉须给出可观察的空间关系")
    if shot["id"] == "P01" and f["主视觉"] != plan["brief"]["候选"][0]["主次关系"]:
        raise ValueError("主视觉须兑现胜选方案的主次关系")
    if body is None:
        return
    action = body[ACT]
    cam = body["角色位置与构图模块"]
    face = action["动作选项"]["人物表情神态"]
    for key, value in (
        ("主视觉", action["执行指令"]), ("主视觉", action["整体视觉"]),
        ("主视觉", cam["多角色交互与排列"]["视觉重心分布"]),
        ("上界", cam["人物相对裁切"]["上边界"]), ("下界", cam["人物相对裁切"]["下边界"]),
        ("持机关系", action["镜头语言"]["拍摄方式"]),
        ("同源保留", shot["pose_camera"]["pose_quote"]),
    ):
        if f[key] not in value:
            raise ValueError(f"frame.{key} 与实际成稿不一致")
    if [m for m in MODES if m in action["执行指令"]] != [plan["shooting_mode"]]:
        raise ValueError("执行指令须明确拍法")
    if plan["shooting_mode"] == "对镜自拍" and not (
        "镜" in f["持机关系"] and "手机" in f["持机关系"] and "手" in f["持机关系"].replace("手机", "")
    ):
        raise ValueError("对镜自拍须写明镜面、手机和持机手")
    if f["可见性"] == "不露脸":
        for text in (face["眼神控制"], face["嘴部细节"], cam["角色姿态与朝向"]["视线焦点"]):
            if not re.search("画外|出框|被遮|不可见|不入画|框外", text) or re.search("直视|眨眼|抿嘴|对视", text):
                raise ValueError("不露脸须写明画外或遮挡，不虚构表情")


def identity_only(before, after):
    """Return a reviewable diff. Changes to non-identity choices fail closed."""
    changes = []
    def compare(a, b, path):
        if a == b:
            return
        if path in {("profile_prompt",), ("identity_refs",), ("reference_rules",)} or (
                len(path) == 6 and path[0] == "shots" and
                path[2:] == ("action_json", ROOT_KEY, "角色与服装", "来源")) or (
                len(path) == 7 and path[0] == "shots" and
                path[2:6] == ("action_json", ROOT_KEY, "角色与服装", "角色") and
                path[-1] in {"来源", "persona锚点", "年龄段感", "体型与骨架", "发型状态"}):
            changes.append({"path": list(path), "before": a, "after": b})
        elif isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
            for k in a:
                compare(a[k], b[k], path + (k,))
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, item in enumerate(a):
                compare(item, b[i], path + (i,))
        else:
            raise ValueError("换角色改动了创作内容 " + ".".join(map(str, path)))
    compare(before, after, ())
    # Non-identity attachment instructions cannot be repurposed during a swap.
    for p in (before, after):
        if p.get("reference_rules") and not isinstance(p.get("identity_refs"), list):
            raise ValueError("请明确身份附件序号")
    def fixed_refs(p):
        return [(i, rule) for i, rule in enumerate(p.get("reference_rules", []), 1)
                if i not in (p.get("identity_refs") or [])]
    # Keep roles unchanged when replacing an existing board. When adding the
    # first board to a text-only identity, allow only the canonical instruction.
    if before.get("reference_rules") != after.get("reference_rules"):
        if before.get("identity_refs") or after.get("reference_rules", []) != [
            *before.get("reference_rules", []), "只参考成年角色身份与体态，沿用原稿全部创作决定"
        ]:
            raise ValueError("仅换角色须保留原附件职责，新增身份板使用标准身份说明")
    if fixed_refs(before) != fixed_refs(after):
        raise ValueError("换角色不能改变非身份附件")
    return changes
