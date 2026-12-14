"""Lightweight anti-laziness and quality-gate linter for dy-girl v13.0.0 prompts. Exit 1 on FAIL."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

import image_prompt

BANNED_ZH = ("奶油虚化", "慢门", "光轨", "拖影", "电影感", "大片感", "杰作", "8K", "8k", "冷白荧光", "影棚背景", "商业精修大片",
             "厚实不透内衬", "无走光风险", "无走光", "严密遮挡", "全程保持完整不透", "安全覆盖",
             "色气", "情欲", "情趣", "擦边", "挑逗", "性暗示", "爆乳", "露下胸")
BANNED_EN = ("8k", "masterpiece", "cinematic", "creamy bokeh", "bokeh", "award-winning", "slow motion", "slow-mo")
LONG_ARM_PHRASES = ("手臂高举", "高举手机", "前臂伸向画", "手臂伸向画")
VAGUE_ZH = ("精致妆容", "穿着漂亮", "氛围感满满", "高级感十足", "微笑看镜头", "完美身材")
NEGATION_ZH = ("非", "无", "不", "没有", "避免", "禁止", "不要", "拒绝", "零", "严禁", "绝无", "绝不", "杜绝")
PLACEHOLDER_RE = re.compile(r"\{\{|\}\}|TODO|XXX|_{3,}")


def has_positive_hit(text: str, term: str) -> bool:
    for m in re.finditer(re.escape(term), text, re.IGNORECASE):
        prefix = text[max(0, m.start() - 6):m.start()]
        if not any(neg in prefix for neg in NEGATION_ZH):
            return True
    return False


def lint_image(text: str, label: str) -> tuple[list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []

    if PLACEHOLDER_RE.search(text):
        fails.append("残留未替换占位符（{{ / TODO / XXX / ___）")

    try:
        card = image_prompt.extract_json_from_markdown(text)
        body = image_prompt.validate_card(card)
    except Exception as exc:
        fails.append(f"20 字段 JSON 动作卡校验失败：{exc}")
        return fails, warns

    authored = " ".join(v for _, v in image_prompt.field_values(body))
    for term in BANNED_ZH + BANNED_EN:
        if has_positive_hit(authored, term):
            fails.append(f"包含禁止棚拍/大片词：{term}")

    capture = body["拍摄与机位"]["自拍方式与物理"]
    if "前置自拍" in capture:
        for phrase in LONG_ARM_PHRASES:
            if has_positive_hit(authored, phrase):
                fails.append(f"前置自拍严禁出现长臂穿帮描写：{phrase}")

    for vague in VAGUE_ZH:
        if has_positive_hit(authored, vague):
            warns.append(f"存在空泛套话“{vague}”，建议换成具体视觉/感官描写")

    total_chars = image_prompt.char_len(authored)
    if total_chars < 220:
        fails.append(f"20 字段有效画面描写总字数过短（{total_chars} 字 < 220 字），疑似敷衍偷懒")

    return fails, warns


def lint_video(text: str, label: str) -> tuple[list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []
    if PLACEHOLDER_RE.search(text):
        fails.append("残留未替换占位符")
    if not re.search(r"\d+\s*[—–\-~至到]\s*\d+", text):
        fails.append("视频提示词缺少时间轴（如 0–4秒）")
    for term in BANNED_ZH + BANNED_EN:
        if has_positive_hit(text, term):
            fails.append(f"包含禁止词：{term}")
    if image_prompt.char_len(text) < 120:
        fails.append("视频提示词有效字数过短（< 120 字）")
    return fails, warns


def main() -> int:
    parser = argparse.ArgumentParser(description="dy-girl v13.0.0 prompt linter")
    parser.add_argument("--mode", choices=("image", "video"), default="image")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    exit_code = 0
    for target in args.files:
        if target == "-":
            content = sys.stdin.read()
            label = "<stdin>"
        else:
            p = Path(target)
            content = p.read_text(encoding="utf-8")
            label = str(p)
        fails, warns = lint_video(content, label) if args.mode == "video" else lint_image(content, label)
        if fails:
            exit_code = 1
            print(f"FAIL {label}:")
            for f in fails:
                print(f"  - {f}")
        else:
            print(f"PASS {label}")
        for w in warns:
            print(f"  WARN: {w}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
