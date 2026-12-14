"""Local evidence for the six independent dimensions of a still photograph."""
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


def stub(refs):
    return {r["id"]: dict(role=r["role"], seen="", why="", keep=["", ""]) for r in refs}


def validate(notes, ids):
    obs = notes.get("observations")
    if not isinstance(obs, dict) or set(obs) != set(ids) or len(obs) != len(TARGETS):
        raise ValueError("六图必须全部逐张观察，旧图片请用原抽图重新填写六维记录")
    by_role = {}
    used = set()
    for rid, entry in obs.items():
        role = entry.get("role") if isinstance(entry, dict) else None
        if not isinstance(role, str) or role not in TARGETS or role in by_role:
            raise ValueError(f"{rid} 六图须各负责一个不同维度")
        by_role[role] = rid
        seen = ip.require_text(entry.get("seen"), f"{rid} 可见事实", 12)
        why = ip.require_text(entry.get("why"), f"{rid} 画面关系与取舍", 8)
        keep = entry.get("keep")
        if not isinstance(keep, list) or len(keep) < 2:
            raise ValueError(f"{rid} keep 至少摘录两条可见细节")
        for part in keep:
            part = ip.require_text(part, f"{rid} keep", 4)
            if part not in seen:
                raise ValueError(f"{rid} keep「{part}」不在实见记录中")
        for text in (seen, why, *keep):
            key = re.sub(r"\W+", "", text)
            if key in used:
                raise ValueError(f"{rid} 六图观察、解释或保留短语重复")
            used.add(key)
    if not isinstance(notes.get("reference"), dict) or notes["reference"].get("source") != by_role[MOTION]:
        raise ValueError("reference.source 必须是动作与机位共同来源")
    sources = notes["wardrobe"]["sources"]
    if sources and all(s in ids for s in sources) and by_role[OUTFIT] not in sources:
        raise ValueError("wardrobe.sources 需包含服装维度来源，用户指定服装单独保留")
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
        matches[rid] = {"role": role, "fields": hits}
    return matches
