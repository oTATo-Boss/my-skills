#!/usr/bin/env python3
"""Consistency checker for the standalone dy-girl skill package."""

from __future__ import annotations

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

    for req in ("references/aesthetic-method.md", "references/video-method.md"):
        if not (ROOT / req).exists():
            errors.append(f"Missing {req}")

    for script_name, args, expected in (
        ("pick_refs.py", [], 4),
        ("pick_refs.py", ["--limit", "2"], 4),
        ("pick_refs.py", ["--role", "造型参考"], 1),
        ("pick_video_plan.py", [], 4),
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
            roles = {ref.get("role") for ref in references}
            if roles != {"环境参考", "造型参考", "姿态表情参考", "光影质感参考"}:
                errors.append(f"{script_name}: missing distinct default reference roles")
            if {ref["id"] for ref in pools.get("references", [])} != {ref["id"] for ref in references}:
                errors.append(f"{script_name}: legacy pools should match the default reference group")
            if len({ref["id"] for ref in references}) != expected or any(
                not pathlib.Path(ref["file"]).is_file() for ref in references
            ):
                errors.append(f"{script_name}: default references must be distinct local images")
        if args[:1] == ["--role"] and [ref.get("role") for ref in references] != [args[1]]:
            errors.append(f"{script_name}: targeted draw should return only {args[1]}")
    return errors


def main() -> int:
    errors = check_versions() + check_links() + check_assets_and_cli()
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
