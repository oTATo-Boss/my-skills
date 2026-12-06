#!/usr/bin/env python3
"""Consistency checker for the x-girl skill package.

Checks:
1. Version consistency across SKILL.md, package.json, README.md, SOURCE.md, and ../SKILLS_INDEX.md.
2. Internal relative Markdown links (target file existence + heading anchor existence).
3. Absence of stale pre-v5.8 contract phrases.
4. Reference library manifest and reference_index.py CLI health.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

STALE_PHRASES = [
    "prompt writing handed downstream",
    "提示词撰写与结构：交给用户的提示词 Skill",
    "对外输出仍是[创作分张参数表]",
    "必读五份",
    "先读五份必读",
]


def extract_headings(text: str) -> set[str]:
    anchors: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not m:
            continue
        raw = m.group(1).strip()
        # GitHub-style slugification preserving CJK characters
        slug = raw.lower()
        slug = re.sub(r"[^\w\u4e00-\u9fff\-\s]", "", slug)
        slug = re.sub(r"\s+", "-", slug).strip("-")
        anchors.add(slug)
        anchors.add(raw.lower())
    return anchors


def check_versions() -> list[str]:
    errors: list[str] = []
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    expected = pkg["version"]

    skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r'^\s*version:\s*"([^"]+)"', skill_md, re.M)
    if not m or m.group(1) != expected:
        errors.append(f"SKILL.md version mismatch: got {m.group(1) if m else None}, expected {expected}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"当前版本为\s*([0-9]+\.[0-9]+\.[0-9]+)", readme)
    if not m or m.group(1) != expected:
        errors.append(f"README.md version mismatch: got {m.group(1) if m else None}, expected {expected}")

    source = (ROOT / "SOURCE.md").read_text(encoding="utf-8")
    m = re.search(r"^- version:\s*([0-9]+\.[0-9]+\.[0-9]+)", source, re.M)
    if not m or m.group(1) != expected:
        errors.append(f"SOURCE.md version mismatch: got {m.group(1) if m else None}, expected {expected}")

    parent_index = ROOT.parent / "SKILLS_INDEX.md"
    if parent_index.exists():
        idx_text = parent_index.read_text(encoding="utf-8")
        m = re.search(r"\[x-girl\]\(x-girl/SKILL\.md\).*?v([0-9]+\.[0-9]+\.[0-9]+)", idx_text)
        if not m or m.group(1) != expected:
            errors.append(
                f"../SKILLS_INDEX.md x-girl version mismatch: got {m.group(1) if m else None}, expected {expected}"
            )
    return errors


def check_links_and_stale() -> list[str]:
    errors: list[str] = []
    heading_cache: dict[pathlib.Path, set[str]] = {}

    for md in sorted(ROOT.rglob("*.md")):
        rel = md.relative_to(ROOT)
        if rel.parts[0] == "assets" and rel.name != "README.md":
            continue
        text = md.read_text(encoding="utf-8")

        if rel.name != "SOURCE.md":
            for phrase in STALE_PHRASES:
                if phrase in text:
                    errors.append(f"{rel}: contains stale contract phrase {phrase!r}")

        for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
            link = m.group(2).strip()
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            if link.startswith("<") and link.endswith(">"):
                link = link[1:-1]
            if link.startswith("/"):
                # External absolute evidence link in SOURCE.md
                continue
            if link.startswith("#"):
                target = md
                anchor = link[1:]
            else:
                parts = link.split("#", 1)
                target = (md.parent / parts[0]).resolve()
                anchor = parts[1] if len(parts) > 1 else ""

            if not target.exists():
                errors.append(f"{rel}: broken link target {link!r}")
                continue
            if anchor and target.suffix == ".md":
                if target not in heading_cache:
                    heading_cache[target] = extract_headings(target.read_text(encoding="utf-8"))
                norm_anchor = anchor.lower()
                if norm_anchor not in heading_cache[target]:
                    errors.append(f"{rel}: missing anchor #{anchor} in {target.name}")
    return errors


def check_assets_and_cli() -> list[str]:
    errors: list[str] = []
    manifest = ROOT / "assets" / "references" / "manifest.json"
    if not manifest.exists():
        errors.append("Missing assets/references/manifest.json")
    else:
        records = json.loads(manifest.read_text(encoding="utf-8"))
        for r in records:
            if r.get("mode") != "露点":
                continue
            ed = r.get("visual", {}).get("editorial")
            if not isinstance(ed, dict):
                errors.append(f"Missing visual.editorial: {r.get('id')}")
                continue
            for field in ("vibe", "hook"):
                vals = ed.get(field)
                if not isinstance(vals, list) or not vals or not all(isinstance(x, str) and x.strip() for x in vals):
                    errors.append(f"Invalid editorial {field}: {r.get('id')}")
            if not isinstance(ed.get("palette_family"), str) or not ed.get("palette_family", "").strip():
                errors.append(f"Invalid editorial palette_family: {r.get('id')}")
    for req in (
        "references/vibe-and-hooks.md",
        "references/x-feed-rhythm.md",
        "references/lighting-finish-recipes.md",
        "references/color-order.md",
        "scripts/history_memory.py",
    ):
        if not (ROOT / req).exists():
            errors.append(f"Missing {req}")
    ref_script = ROOT / "scripts" / "reference_index.py"
    if not ref_script.exists():
        errors.append("Missing scripts/reference_index.py")
    else:
        res = subprocess.run(
            [sys.executable, str(ref_script), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            errors.append(f"reference_index.py --help failed: {res.stderr.strip()}")
    drawer = ROOT / "scripts" / "draw_refs.py"
    if not drawer.exists():
        errors.append("Missing scripts/draw_refs.py")
        return errors
    for args, expected in (([], 8), (["--limit", "5"], 5), (["--role", "光影质感参考"], 1)):
        res = subprocess.run(
            [sys.executable, str(drawer), "--seed", "7", *args],
            capture_output=True, text=True, check=False,
        )
        if res.returncode != 0:
            errors.append(f"draw_refs.py failed: {res.stderr.strip()}")
            continue
        refs = json.loads(res.stdout)["references"]
        if len({ref["id"] for ref in refs}) != expected or any(
            not pathlib.Path(ref["file"]).is_file() or ref["mode"] != "露点" for ref in refs
        ):
            errors.append(f"draw_refs.py {args}: expected {expected} valid references")
        if not args:
            roles = [ref["role"] for ref in refs]
            if roles != [
                "场景参考", "背景参考", "妆造参考", "表情参考",
                "动作参考", "构图参考", "光影参考", "质感参考",
            ]:
                errors.append("draw_refs.py: expected one candidate for each of the eight facets")
        if args[:1] == ["--role"] and [ref["role"] for ref in refs] != [args[1]]:
            errors.append(f"draw_refs.py: targeted draw should return only {args[1]}")
    if manifest.exists():
        records = json.loads(manifest.read_text())
        excluded = [arg for record in records if record.get("mode") == "露点" for arg in ("--exclude", record["id"])]
        empty = subprocess.run([sys.executable, str(drawer), "--seed", "7", *excluded], capture_output=True, text=True)
        if empty.returncode or json.loads(empty.stdout).get("reference_status") != "empty":
            errors.append("draw_refs.py: a fully excluded pool must return reference_status=empty")
    for path in (drawer, ref_script):
        if not path.exists():
            continue
        args = ["--query", "镜"] if path == ref_script else []
        alternate = subprocess.run([sys.executable, str(path), "--mode", "擦边", *args],
                                   capture_output=True, text=True, check=False)
        if alternate.returncode != 2:
            errors.append(f"{path.name}: retired mode is still callable")
    linter = ROOT / "scripts" / "lint_prompt.py"
    if not linter.exists():
        errors.append("Missing scripts/lint_prompt.py")
    else:
        good_prompt = (
            "3:4竖幅极近手机贴脸俯拍，人物占满画面主体。图1保持她的五官、脸型、冷白嫩滑肤色与酒红长卷发。"
            "她半躺在铺白长毛毯的床沿，单手撑床支撑重心，另一手轻提浅蓝蕾丝细带衣摆，颈间细银链与黑蕾丝边形成锐利材质对比，"
            "下身搭透肉白丝袜口微勒大腿。她微微仰头，眼睛直视近距手机镜头，嘴唇微启。右侧落地窗柔和自然窗光把白墙与白纱帘"
            "变成天然反光板，打亮冷白肌肤与发丝高光，阴影极浅，真实手机清透直出画质，织物纹理清晰。"
        )
        ok_res = subprocess.run([sys.executable, str(linter), "-"], input=good_prompt, capture_output=True, text=True, check=False)
        if ok_res.returncode != 0:
            errors.append(f"lint_prompt.py failed on valid prompt: {ok_res.stdout.strip()}")
        bad_res = subprocess.run([sys.executable, str(linter), "-"], input="旧酒店暖黄壁灯，其余同上，8k masterpiece。", capture_output=True, text=True, check=False)
        if bad_res.returncode == 0:
            errors.append("lint_prompt.py should fail on banned/incomplete prompt")
    return errors


def main() -> int:
    errors = []
    errors.extend(check_versions())
    errors.extend(check_links_and_stale())
    errors.extend(check_assets_and_cli())
    if errors:
        print("x-girl consistency check FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    print(f"x-girl v{pkg['version']} consistency check PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
