"""Local evidence for six independently studied sources of a still photograph."""
from __future__ import annotations

import re

import image_prompt as ip
import reference_lock as lock

MOTION = "动作姿态与机位构图"
FACE = "表情与眼神"
OUTFIT = "服装"
TARGETS = {
    "场景与环境": ("scene", "light"),
    OUTFIT: tuple(lock.CLOTHES),
    "妆造": ("hair", "accessories"),
    FACE: ("gaze", "lips"),
    MOTION: ("camera", "crop", "angle", "pose", "hands"),
    "后期与滤镜": ("finish", "color"),
}
PATHS = {
    **lock.FIELDS,
    "hair": ("人物与妆发", "妆面与发丝状态"),
    "lips": ("姿态与神态", "唇态与微情绪"),
    "color": ("空间光比与质感", "暗调氛围与色彩反差"),
}


READING = {"seen": ("全幅关系", 12), "detail": ("局部证据", 8), "why": ("好看在哪里", 8)}


def validate_readings(readings, ids):
    if not isinstance(readings, dict) or set(readings) != set(ids) or len(readings) != 6:
        raise ValueError("赏析必须逐张覆盖本轮六图")
    used = set()
    for rid, entry in readings.items():
        if not isinstance(entry, dict) or entry.keys() != READING.keys():
            raise ValueError(f"{rid} 先独立赏析，只写 seen、detail、why，暂不分工")
        for key, (label, size) in READING.items():
            value = ip.require_text(entry[key], f"{rid} {label}", size)
            unique(used, value, rid)
    return used


def unique(used, text, rid):
    key = re.sub(r"\W+", "", text)
    if key in used:
        raise ValueError(f"{rid} 六图观察、解释或保留短语重复")
    used.add(key)


def validate(notes, ids, readings, anchor=None):
    used = validate_readings(readings, ids)
    obs = notes.get("observations")
    if not isinstance(obs, dict) or set(obs) != set(ids):
        raise ValueError("六图必须全部逐张取舍")
    ip.require_text(notes.get("fit"), "组合成立的理由与冲突取舍", 12)
    by_role = {}
    for rid, entry in obs.items():
        if not isinstance(entry, dict) or any(entry.get(k) != v for k, v in readings[rid].items()):
            raise ValueError(f"{rid} 与分工前的独立赏析不符")
        role = entry.get("role")
        if not isinstance(role, str) or role not in TARGETS:
            raise ValueError(f"{rid} 请选择实际落点，可与另一张相同")
        by_role.setdefault(role, []).append(rid)
        unique(used, ip.require_text(entry.get("transfer"), f"{rid} 迁移与取舍", 8), rid)
        keep = entry.get("keep")
        if not isinstance(keep, list) or not keep:
            raise ValueError(f"{rid} keep 至少摘录一处能辨认的关系")
        for part in keep:
            part = ip.require_text(part, f"{rid} keep", 4)
            if part not in entry["seen"] and part not in entry["detail"]:
                raise ValueError(f"{rid} keep「{part}」不在实见记录中")
            unique(used, part, rid)
    ref = notes.get("reference")
    source = ref.get("source") if isinstance(ref, dict) else None
    if source not in by_role.get(MOTION, []) or (anchor and source != anchor):
        raise ValueError("reference.source 必须是动作与机位共同来源，保留用户指定机位")
    sources = notes["wardrobe"]["sources"]
    if sources and all(s in ids for s in sources) and not set(sources).intersection(by_role.get(OUTFIT, [])):
        raise ValueError("wardrobe.sources 需包含服装来源，用户指定服装单独保留")
    return by_role


def check(shot, obs):
    body = shot["action_json"][ip.ROOT_KEY]
    fields = {key: body[group][name] for key, (group, name) in PATHS.items()}
    sid = shot["id"]
    matches = {}
    for rid, item in obs.items():
        role = item["role"]
        evidence = {k: [p for p in item["keep"] if p in fields[k]] for k in TARGETS[role]}
        hits = {k: v for k, v in evidence.items() if v}
        if not hits:
            raise ValueError(f"{sid} 缺少 {rid} {role} 的可见贡献，请核对对应动作卡栏")
        matches[rid] = {"role": role, "fields": hits, "why": item["why"], "transfer": item["transfer"]}
    return matches
