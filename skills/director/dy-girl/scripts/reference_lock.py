"""Bind visible observations to image fields. Visual judgments stay with the reviewer."""
from __future__ import annotations

import re

import image_prompt

FRAME = {
    "camera": ("拍摄与机位", "自拍方式与物理"),
    "crop": ("拍摄与机位", "景别与四边裁切"),
    "angle": ("拍摄与机位", "视角与距离"),
    "pose": ("姿态与神态", "承重支点与大轮廓"),
    "hands": ("姿态与神态", "持机手与空手动作"),
    "gaze": ("姿态与神态", "眼神落点与冷艳掌控"),
    "scene": ("空间光比与质感", "真实室内背景与压暗"),
    "light": ("空间光比与质感", "近距光源与冷白肤质高光"),
    "finish": ("空间光比与质感", "手机原相机暗光质感"),
}
CLOTHES = {
    "top": "上装剪裁与领口贴合",
    "bottom": "下装与丝袜腿脚细节",
    "accessories": "配饰与精致细节",
    "wear": "材质碰撞与贴合受力",
}
FIELDS = {**FRAME, **{k: ("造型与材质对比", v) for k, v in CLOTHES.items()}}


def permissions(pairs):
    result = {}
    for key, quote in pairs:
        if key not in FIELDS or key in result:
            raise ValueError(f"改动须逐项授权，字段无效或重复：{key}")
        result[key] = image_prompt.require_text(quote, f"{key} 用户原话", min_units=2)
    return result


def camera_mode(text):
    found = [name for name in image_prompt.MODES if name in text]
    if len(found) != 1:
        raise ValueError("reference.camera 需明确原图的一种拍法，无法判断时另选实图")
    return found[0]


# Only positive catalogue cues. Absence of a cue is not evidence that an item was absent.
ACCESSORIES = {
    "发饰": r"猫耳|耳形发饰|猫咪耳",
    "颈饰": r"颈饰|颈带|颈圈|颈环|项圈|颈链|项链|颈部饰品|choker",
    "眼镜": r"眼镜|圆框|镜架|镜腿|镜框|镜片|金属框",
    "腿环": r"腿环|腿带|腿箍|腿圈|袜环",
    "腰链": r"腰链|腰间.{0,6}链",
}


def check_catalogue_outfit(rid, row, seen):
    design = row["visual"]["design_notes"]
    clothing = design["clothing"]
    observed = "；".join(seen.values())
    for waist, opposite in (("高腰", "低腰"), ("低腰", "高腰")):
        if waist in clothing and (waist not in observed or opposite in observed):
            raise ValueError(f"{rid} 原图记录为{waist}，请先核对腰线")
    if "下摆收进" in clothing and (not re.search("收进|扎进|塞进|扎入|塞入", observed)
                                  or re.search("露腰|露脐|外放", observed)):
        raise ValueError(f"{rid} 原图下摆收进高腰，不能自行改为露腰上衣")
    for label, pattern in ACCESSORIES.items():
        if re.search(pattern, clothing + " " + design["grooming"], re.I) and not re.search(pattern, observed, re.I):
            raise ValueError(f"{rid} 请对照原图核实{label}，先记录实见，再处理授权改动")


def bind(notes, motion_source, rows, allowed):
    ref = notes.get("reference")
    if not isinstance(ref, dict) or set(ref) != {"source", *FRAME} or ref["source"] != motion_source:
        raise ValueError("reference 须指定动作机位来源并填写各维度的画面描述")
    source = ref["source"]
    values = {k: image_prompt.require_text(ref[k], f"reference.{k}") for k in FRAME}
    original = camera_mode(values["camera"])
    facets = rows[source]["visual"]["facets"]
    evidence = " ".join(facets[k]["observation"] for k in ("pose", "composition"))
    for cue, method in (("对镜", "对镜自拍"), ("前置", "前置自拍"), ("他拍", "他拍")):
        if cue in evidence and original != method:
            raise ValueError(f"{source} 图库记录为{method}，核实原图拍法后再写 reference.camera")

    # Gaze comes from the expression source, checked separately in every shot.
    outfit = notes["wardrobe"]
    sources = outfit["sources"]
    seen = outfit["seen"]
    if not isinstance(seen, dict) or set(seen) != set(CLOTHES):
        raise ValueError("图片 wardrobe.seen 须分 top、bottom、accessories、wear 记录原貌")
    for key, text in seen.items():
        values[key] = image_prompt.require_text(text, f"wardrobe.seen.{key}")
    if len(sources) == 1:
        rid = sources[0].removeprefix("指定:")
        if rid in rows:
            check_catalogue_outfit(rid, rows[rid], seen)
    if len(set(values.values())) != len(values):
        raise ValueError("逐栏观察，不能重复同一段说明")

    changes = notes.get("changes", {})
    if not isinstance(changes, dict) or changes.keys() != allowed.keys():
        raise ValueError("changes 与抽图时逐项记录的用户授权范围不一致")
    edited = set(allowed) & CLOTHES.keys()
    mode = outfit["mode"]
    if (mode == "原款") != (not edited) or (mode == "自主设计" and edited != CLOTHES.keys()):
        raise ValueError("wardrobe 默认原款，局部调整须逐项授权，自主设计须明确授权整套")
    for key, pair in changes.items():
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"changes.{key} 须为原文与替换短语一对")
        before, after = (image_prompt.require_text(s, key, min_units=1) for s in pair)
        if values[key].count(before) != 1 or before == after:
            raise ValueError(f"changes.{key} 原文须在对应栏唯一命中且确有变化")
        values[key] = image_prompt.require_text(values[key].replace(before, after, 1), key)
    check_physics(camera_mode(values["camera"]), " ".join(values.values()))
    return values


def check_physics(method, text):
    if method == "对镜自拍" and any(c in text for c in ("前置自拍", "前置手机", "前置镜头", "前摄", "机身不入镜")):
        raise ValueError("对镜自拍与前摄或机身出画描述冲突")
    if method == "前置自拍" and any(c in text for c in ("对镜自拍", "拍镜中倒影", "机身入镜")):
        raise ValueError("前置自拍与对镜或机身入镜描述冲突")


def seed(card, values):
    body = card[image_prompt.ROOT_KEY]
    for key, (group, name) in FIELDS.items():
        body[group][name] = values[key]


def check_shot(shot, values, allowed):
    body = shot["action_json"][image_prompt.ROOT_KEY]
    actual = {k: body[group][name] for k, (group, name) in FIELDS.items()}
    different = {k for k in FIELDS if actual[k] != values[k]}
    # The first picture establishes the series. Later frames can move as a unit.
    moving = {"camera", "angle", "crop", "pose", "hands", "gaze"}
    fixed = set(FIELDS) if shot["id"] == "P01" else (set(FIELDS) - moving) | set(allowed)
    if fixed & different:
        key = sorted(fixed & different)[0]
        raise ValueError(f"{shot['id']} 偏离已确认的 {key}，请核实原图和用户约束")
    if different & (moving - {"gaze"}):
        image_prompt.require_text(shot.get("derivation"), f"{shot['id']} 动作与机位如何共同变化", 8)
        if "pose" in different and not different & {"camera", "crop", "angle", "hands"}:
            raise ValueError(f"{shot['id']} 姿势变化请同时核对手部、机位或裁切")
    authored = " ".join(v for _, v in image_prompt.field_values(body))
    check_physics(camera_mode(actual["camera"]), authored)
    locked = " ".join(values.values())
    for label, pattern in ACCESSORIES.items():
        if re.search(pattern, authored, re.I) and not re.search(pattern, locked, re.I):
            raise ValueError(f"{shot['id']} 在其他栏新增了{label}，请核实原图和授权")
