#!/usr/bin/env python3
"""Consistency checker for the standalone dy-girl skill package."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def extract_headings(text: str) -> set[str]:
    anchors: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not m:
            continue
        raw = m.group(1).strip()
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

    return errors


def check_links() -> list[str]:
    errors: list[str] = []
    heading_cache: dict[pathlib.Path, set[str]] = {}
    for md in sorted(ROOT.rglob("*.md")):
        rel = md.relative_to(ROOT)
        text = md.read_text(encoding="utf-8")
        for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
            link = m.group(2).strip()
            if link.startswith(("http://", "https://", "mailto:", "/")):
                continue
            if link.startswith("#"):
                target, anchor = md, link[1:]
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
                if anchor.lower() not in heading_cache[target]:
                    errors.append(f"{rel}: missing anchor #{anchor} in {target.name}")
    return errors


def check_assets_and_cli() -> list[str]:
    errors: list[str] = []
    manifest_path = ROOT / "assets" / "references" / "manifest.json"
    if not manifest_path.exists():
        errors.append("Missing assets/references/manifest.json")
    else:
        records = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not records:
            errors.append("assets/references/manifest.json is empty")
        missing = [r["file"] for r in records if not (ROOT / r["file"]).exists()]
        if missing:
            errors.append(f"Missing {len(missing)} reference image(s), e.g. {missing[0]}")
        if len({r["id"] for r in records}) != len(records):
            errors.append("Duplicate library IDs")
        for r in records:
            visual = r["visual"]
            frame = visual.get("frame", {})
            image = ROOT / r["file"]
            if image.is_file() and hashlib.sha256(image.read_bytes()).hexdigest() != visual["review"]["image_sha256"]:
                errors.append(f"Changed library image {r['id']}")
            if not frame.get("crop") or type(frame.get("eyes")) is not bool:
                errors.append(f"Unreviewed frame {r['id']}")
            if not re.fullmatch("[0-9a-f]{512}", visual["review"].get("luma16", "")):
                errors.append(f"Invalid attachment fingerprint {r['id']}")
            if bool(visual["design_notes"].get("gaze")) != frame.get("eyes"):
                errors.append(f"Inconsistent gaze {r['id']}")
            notes = r.get("visual", {}).get("design_notes", {})
            if not all(isinstance(notes.get(key), str) for key in ("clothing", "grooming", "gaze", "post")):
                errors.append(f"Missing six-role design notes: {r.get('id')}")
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
        "templates/prompt_template.md",
        "templates/mode_template.json",
        "references/beauty-standard.md",
        "references/visual-benchmarks.md",
        "references/creative-fidelity.md",
        "references/generation-review.md",
        "references/image-direction.md",
        "references/visual-contrast.md",
        "references/reference-learning.md",
        "references/fashion-design.md",
        "references/character-performance.md",
        "references/creative-direction.md",
        "references/aesthetic-review.md",
        "references/atmosphere.md",
        "references/output-format.md",
        "references/examples/README.md",
        "references/examples/experimental/README.md",
        "references/examples/approved/README.md",
        "references/examples/rejected/red-frames.md",
        "references/examples/rejected/velvet.md",
        "references/examples/rejected/evening.md",
        "scripts/compile_prompt.py",
        "scripts/image_prompt.py",
        "references/aesthetic-method.md",
        "references/video-method.md",
        "references/execution-core.md",
        "references/vibe-and-hooks.md",
        "references/douyin-rhythm.md",
        "references/lighting-finish-recipes.md",
        "references/color-order.md",
        "references/troubleshooting.md",
        "scripts/history_memory.py",
    ):
        if not (ROOT / req).exists():
            errors.append(f"Missing {req}")

    for script_name, args, expected in (
        ("pick_refs.py", [], 6),
        ("pick_refs.py", ["--limit", "2"], 4),
        ("pick_refs.py", ["--role", "造型参考"], 1),
        ("pick_refs.py", ["--role", "造型参考", "--query", "测试无匹配__20261204"], 0),
        ("pick_video_plan.py", [], 6),
        ("pick_video_plan.py", ["--plans", "2", "--refs", "2"], 4),
        ("pick_video_plan.py", ["--refs", "0"], 0),
    ):
        script = ROOT / "scripts" / script_name
        if not script.exists():
            errors.append(f"Missing scripts/{script_name}")
            continue
        res = subprocess.run([sys.executable, str(script), "--seed", "1", *args],
                             capture_output=True, text=True, check=False)
        if res.returncode != 0:
            errors.append(f"{script_name} failed: {res.stderr.strip()}")
            continue
        output = json.loads(res.stdout)
        pools = output.get("visual_reference_candidates", output)
        references = pools.get("scene_atmosphere_candidates", []) + pools.get("pose_styling_candidates", [])
        if len(references) != expected:
            errors.append(f"{script_name} {args}: expected {expected} references, got {len(references)}")
        if not args:
            roles = [ref.get("role") for ref in pools.get("references", [])]
            if roles != [
                "场景与环境", "服装", "妆造", "表情与眼神", "动作姿态与机位构图", "后期与滤镜",
            ]:
                errors.append(f"{script_name}: expected one candidate for each of the six facets")
            if {ref["id"] for ref in pools.get("references", [])} != {ref["id"] for ref in references}:
                errors.append(f"{script_name}: legacy pools should match the default reference group")
            if len({ref["id"] for ref in references}) != expected or any(
                not pathlib.Path(ref["file"]).is_file() for ref in references
            ):
                errors.append(f"{script_name}: default references must be distinct local images")
        if args[:1] == ["--role"] and expected and [ref.get("role") for ref in references] != [args[1]]:
            errors.append(f"{script_name}: targeted draw should return only {args[1]}")
        if "--query" in args and (pools.get("reference_status") != "empty" or pools.get("missing_roles") != [args[1]]):
            errors.append(f"{script_name}: an empty targeted draw should report its missing role")
    return errors


def check_prompt_formats() -> list[str]:
    errors: list[str] = []
    checker = ROOT / "scripts" / "lint_prompt.py"
    body = (
        "朋友在宽阔的室内过道用手机拍摄，依照指定的机位高举手机。人物沿可见路径自然走两步，"
        "到窗侧停下来，侧身整理外套并抬眼看向朋友所在的镜头。左侧窗光照亮脸、衣领和手背，"
        "背景保留可辨的门框与墙面，远处自然减弱。浅色短外套叠穿深灰内搭，袖口与窗光有明暗层次。"
        "拍摄者让出人物走动的路线，人在停下时取景也随之稳定。衣服宽松处随着转身自然移动，"
        "脸部保留清楚的自然表情，拍摄者根据人物的视线小幅调整取景。鞋底踩到地面与抬眼的先后清晰，"
        "使用自然光和正常的环境曝光，保留窗户的形状和两侧墙面不同的受光。"
    )
    cases = (
        ("single", "【视频梗概】\n8秒随手拍，全程单镜头。\n【参考素材】\n无。\n【内容】\n0–8：" + body),
        ("multi", "【视频梗概】\n8秒随手拍。\n【影片质感】\n手机自然光。\n【素材锁定】\n场景：室内过道。\n角色：成年人物。\n道具：无。\n【分镜】\n镜头01｜0—4秒\n0—4秒：" + body + "\n镜头02｜4—8秒\n4—8秒：转向门边并看向镜头。"),
    )
    for name, prompt in cases:
        result = subprocess.run([sys.executable, str(checker), "--mode", "video", "-"],
                                input=prompt, capture_output=True, text=True, check=False)
        if result.returncode:
            errors.append(f"{name} template with user-selected camera: {result.stdout.strip()}")
    return errors


def main() -> int:
    errors = check_versions() + check_links() + check_assets_and_cli() + check_prompt_formats()
    if errors:
        print("dy-girl consistency check FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    records = json.loads((ROOT / "assets" / "references" / "manifest.json").read_text(encoding="utf-8"))
    print(f"dy-girl v{pkg['version']} consistency check PASSED ({len(records)} standalone references, image + video modes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
