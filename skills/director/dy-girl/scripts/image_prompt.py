"""Compact 20-field Markdown + JSON image prompt compiler and anti-laziness validator (v11.1.0)."""

from __future__ import annotations

import json
from pathlib import Path
import re

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
ROOT_KEY = "抖音手机人像动作卡"
MODES = ("对镜自拍", "前置自拍", "固定支架", "后置自拍", "他拍")
MARKER = "## 4. 画面动作卡（JSON）\n"
EMPTY_RE = re.compile(r"待填|待补|待定|占位|TODO|XXX|同上|\{\{|\}\}|^\.{2,}$")
NO_REFS = "本次无参考图，依据人物锚点与下方 20 字段动作卡直接生成。"

CAPTURE = {
    "对镜自拍": "本人手持手机后置镜头拍摄镜中倒影；画内真实可见手机背面与握机手，手机避开眼鼻唇，另一手自由，镜面左右与距离遵守物理反射关系。",
    "前置自拍": "本人单手举手机前置镜头在臂长内近距自拍；机身与握机手完全留在画外（绝不出现伸向画边的假长臂），空出另一手做自然小动作。",
    "固定支架": "手机固定在画外矮台或支架上用后置镜头定时自拍；人物双手完全自由，视点稳定贴近真实固定机位高度。",
    "后置自拍": "本人单手将手机后置镜头朝向自己，机身与握机手完全留在画外，距离受真实臂长限制，另一手自由。",
    "他拍": "由他人在真实室内距离手持手机后置主摄拍摄，视点与人物明确分离，人物双手自由，不出现隐形持机动作。",
}


def schema() -> dict:
    return json.loads((TEMPLATES / "mode_template.json").read_text(encoding="utf-8"))


def char_len(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", text))


def require_text(value, label: str, min_units: int = 4) -> str:
    if not isinstance(value, str) or not value.strip() or EMPTY_RE.search(value.strip()):
        raise ValueError(f"{label} 需填写具体画面内容，不能留空、写“同上”或保留占位符")
    if char_len(value) < min_units:
        raise ValueError(f"{label} 过于敷衍（需至少 {min_units} 个有效字词），请写出具体视觉细节")
    return value.strip()


def validate_fields(value, template, path: str = "action_json") -> None:
    if isinstance(template, dict):
        if not isinstance(value, dict) or set(value) != set(template):
            keys = set(value) if isinstance(value, dict) else set()
            raise ValueError(f"{path} 字段不符，缺失或多余：{sorted(set(template) ^ keys)}")
        for key, child in template.items():
            validate_fields(value[key], child, f"{path}.{key}")
    else:
        require_text(value, path, min_units=4)


def field_values(node, path=()):
    if isinstance(node, dict):
        for key, child in node.items():
            yield from field_values(child, path + (key,))
    elif isinstance(node, str):
        yield path, node


def validate_card(card: dict, method: str | None = None) -> dict:
    validate_fields(card, schema())
    body = card[ROOT_KEY]
    capture = body["拍摄与机位"]["自拍方式与物理"]
    found = [m for m in MODES if m in capture]
    if len(found) != 1:
        raise ValueError(f"拍摄与机位.自拍方式与物理 须明确且仅写明一种拍法（{ ' / '.join(MODES) }）")
    if method is not None and found[0] != method:
        raise ValueError(f"本张拍法（{found[0]}）与整组 shooting_mode（{method}）不一致")
    return body


def format_references(rules) -> str:
    if not rules:
        return NO_REFS
    lines = []
    for idx, rule in enumerate(rules, 1):
        text = require_text(rule, f"reference_rules[{idx}]", min_units=4)
        lines.append(f"图{idx}：{text}" if not text.startswith(f"图{idx}") else text)
    return "\n".join(lines)


def mode_template(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"未知拍法：{mode}，仅支持 {' / '.join(MODES)}")
    tpl = (TEMPLATES / "prompt_template.md").read_text(encoding="utf-8")
    return tpl.replace("{{CAPTURE_RULES}}", CAPTURE[mode])


def render(plan: dict, shot: dict, ratio: str = "9:16") -> str:
    mode = plan.get("shooting_mode")
    if mode not in MODES:
        raise ValueError(f"design card 缺少合法 shooting_mode（{' / '.join(MODES)}）")
    validate_card(shot.get("action_json"), method=mode)
    profile = require_text(plan.get("profile_prompt"), "profile_prompt", min_units=8)
    refs = format_references(plan.get("reference_rules") or [])
    tpl = mode_template(mode)
    action_str = json.dumps(shot["action_json"], ensure_ascii=False, indent=2)
    return (
        tpl.replace("{{RATIO}}", ratio)
        .replace("{{REFERENCE_RULES}}", refs)
        .replace("{{PROFILE_PROMPT}}", profile)
        .replace("{{ACTION_JSON}}", action_str)
    )


def extract_json_from_markdown(text: str) -> dict:
    if MARKER not in text:
        raise ValueError(f"缺少标准段落标记：{MARKER.strip()}")
    raw = text.split(MARKER, 1)[1].strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", raw).strip()
    return json.loads(raw)
