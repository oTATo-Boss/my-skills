#!/usr/bin/env python3
"""Consistency & end-to-end smoke checker for dy-girl v14.0.0."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def extract_headings(text: str) -> set[str]:
    anchors: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not m:
            continue
        raw = m.group(1).strip()
        slug = re.sub(r"[^\w\u4e00-\u9fff\-\s]", "", raw.lower())
        slug = re.sub(r"\s+", "-", slug).strip("-")
        anchors.add(slug)
        anchors.add(raw.lower())
    return anchors


def check_versions() -> list[str]:
    errors: list[str] = []
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    expected = pkg["version"]

    for fname, pattern in (
        ("SKILL.md", r'^\s*version:\s*"([^"]+)"'),
        ("README.md", r"当前版本为\s*([0-9]+\.[0-9]+\.[0-9]+)"),
        ("SOURCE.md", r"^- version:\s*([0-9]+\.[0-9]+\.[0-9]+)"),
    ):
        text = (ROOT / fname).read_text(encoding="utf-8")
        m = re.search(pattern, text, re.M)
        if not m or m.group(1) != expected:
            errors.append(f"{fname} version mismatch: got {m.group(1) if m else None}, expected {expected}")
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
    records = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not records:
        return ["assets/references/manifest.json is empty"]
    if len({r["id"] for r in records}) != len(records):
        errors.append("Duplicate library IDs")
    for r in records:
        img = ROOT / r["file"]
        if not img.is_file():
            errors.append(f"Missing image {r['file']}")
            continue
        if hashlib.sha256(img.read_bytes()).hexdigest() != r["visual"]["review"]["image_sha256"]:
            errors.append(f"Changed library image {r['id']}")
        if not re.fullmatch("[0-9a-f]{512}", r["visual"]["review"].get("luma16", "")):
            errors.append(f"Invalid luma16 fingerprint {r['id']}")

    for req in (
        "SKILL.md",
        "templates/prompt_template.md",
        "templates/mode_template.json",
        "references/aesthetic-core.md",
        "references/execution-core.md",
        "references/video-core.md",
        "scripts/compile_prompt.py",
        "scripts/image_prompt.py",
        "scripts/reference_lock.py",
        "scripts/six_sources.py",
        "scripts/lint_prompt.py",
        "scripts/pick_refs.py",
        "scripts/pick_video_plan.py",
        "scripts/history_memory.py",
    ):
        if not (ROOT / req).exists():
            errors.append(f"Missing {req}")

    for script_name, args in (
        ("pick_refs.py", ["--seed", "1"]),
        ("pick_video_plan.py", ["--seed", "1"]),
    ):
        res = subprocess.run([sys.executable, str(ROOT / "scripts" / script_name), *args],
                             capture_output=True, text=True, check=False)
        if res.returncode != 0:
            errors.append(f"{script_name} failed: {res.stderr.strip()}")
    return errors


def check_e2e_smoke() -> list[str]:
    errors: list[str] = []
    compiler = ROOT / "scripts" / "compile_prompt.py"
    with tempfile.TemporaryDirectory() as tmp:
        task = pathlib.Path(tmp) / "smoke_task"
        r1 = subprocess.run(
            [sys.executable, str(compiler), "draw", "--blind", "--mode", "image",
             "--session", str(task), "--avoid-recent", "0", "--retain", "D539", "D304", "D383", "D208", "D522", "D229"],
            capture_output=True, text=True, check=False,
        )
        if r1.returncode != 0:
            return [f"draw smoke failed: {r1.stderr.strip()}"]
        draw_rec = json.loads((task / "抽图.json").read_text(encoding="utf-8"))
        library_file = next(r["file"] for r in draw_rec["references"] if r["id"] == "D304")
        guide = (ROOT / "references/execution-core.md").read_text(encoding="utf-8")
        example = guide.split("```json", 1)[1].split("```", 1)[0]
        readings = {rid: {k: row[k] for k in ("seen", "detail", "why")}
                    for rid, row in json.loads(example)["observations"].items()}
        (task / "赏析.json").write_text(json.dumps(readings), encoding="utf-8")
        stage = subprocess.run([sys.executable, str(compiler), "compose", "--session", str(task)],
                               capture_output=True, text=True, check=False)
        if stage.returncode:
            return [f"compose smoke failed: {stage.stderr.strip()}"]
        (task / "观察.json").write_text(example, encoding="utf-8")
        r2 = subprocess.run(
            [sys.executable, str(compiler), "unlock", "--session", str(task)],
            capture_output=True, text=True, check=False,
        )
        if r2.returncode != 0:
            return [f"unlock smoke failed: {r2.stderr.strip()}"]

        plan = json.loads((task / "设计卡.json").read_text(encoding="utf-8"))
        plan["alluring_intent"] = "交膝坐姿与眼镜上方微垂的视线"
        plan["profile_prompt"] = "成年女性，深棕半扎长发，眼尾一颗小痣。"
        shot = plan["shots"][0]
        shot["hook"] = "手机上沿露出低垂的眼睛"
        body = shot["action_json"]["抖音手机人像动作卡"]
        body["视觉核心意图"].update(第一眼焦点="白色领口托起暗色镜框，发丝落到侧脸",
                                  剪裁露肤与反差亮点="收进裤腰的白衣和短裤平直底边相接")
        body["人物与妆发"].update(身份与体态锚点=plan["profile_prompt"], 妆面与发丝状态="深色长直发贴脸，发束在领边分开")
        body["姿态与神态"]["唇态与微情绪"] = "手机遮住唇线，眉心松开，眼尾微收"
        body["空间光比与质感"].update(暗调氛围与色彩反差="米棕地毯比背后低柜明亮",
                                      身材曲线与光影张力="腰侧几道斜褶落入阴影，领口亮一点")
        (task / "设计卡.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

        # 1) Normal compile_and_lint should PASS
        r3 = subprocess.run(
            [sys.executable, str(compiler), "compile_and_lint", "--session", str(task)],
            capture_output=True, text=True, check=False,
        )
        if r3.returncode != 0:
            errors.append(f"compile_and_lint smoke failed: {r3.stderr.strip()}")

        # 2) Anti-library-upload gate MUST reject passing a library image as --attachment
        r4 = subprocess.run(
            [sys.executable, str(compiler), "compile_and_lint", "--session", str(task), "--attachment", library_file],
            capture_output=True, text=True, check=False,
        )
        if r4.returncode == 0:
            errors.append("anti-library-upload gate failed to block library image attachment")
    return errors


def main() -> int:
    errors = check_versions() + check_links() + check_assets_and_cli() + check_e2e_smoke()
    if errors:
        print("dy-girl consistency check FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    records = json.loads((ROOT / "assets" / "references" / "manifest.json").read_text(encoding="utf-8"))
    print(f"dy-girl v{pkg['version']} consistency check PASSED ({len(records)} standalone references, 20-field JSON + anti-upload verified).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
