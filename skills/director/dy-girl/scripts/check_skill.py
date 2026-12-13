#!/usr/bin/env python3
"""Consistency & end-to-end smoke checker for dy-girl v11.1.0."""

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
             "--session", str(task), "--avoid-recent", "0", "--seed", "7"],
            capture_output=True, text=True, check=False,
        )
        if r1.returncode != 0:
            return [f"draw smoke failed: {r1.stderr.strip()}"]
        draw_rec = json.loads((task / "抽图.json").read_text(encoding="utf-8"))
        hero = draw_rec["references"][0]["id"]
        hero_file = draw_rec["references"][0]["file"]

        (task / "观察.json").write_text(
            json.dumps({
                "hero_refs": [hero],
                "wardrobe": {
                    "mode": "自主设计", "sources": [],
                    "seen": "本测试只使用抽图编号验证流程，不推断图中服装。",
                    "decision": "以暗酒红鱼骨蕾丝、心形抹胸和蓬松毛绒滑肩袖套表现软硬对比。",
                    "keep": ["暗酒红鱼骨蕾丝", "心形抹胸", "蓬松毛绒滑肩袖套"],
                },
                "observations": {hero: "暗调室内落地镜前侧身顶胯，靠高反差近光打亮冷白肩颈与紧身曲线抓人。"},
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        r2 = subprocess.run(
            [sys.executable, str(compiler), "unlock", "--session", str(task)],
            capture_output=True, text=True, check=False,
        )
        if r2.returncode != 0:
            return [f"unlock smoke failed: {r2.stderr.strip()}"]

        plan = json.loads((task / "设计卡.json").read_text(encoding="utf-8"))
        plan["alluring_intent"] = "暗调对镜侧身顶胯突出极细腰臀曲线与冷白锁骨反差"
        plan["shooting_mode"] = "对镜自拍"
        plan["profile_prompt"] = "成年女性，冷白通透肤色，鹅蛋脸型，深酒红大波浪长发，丰盈胸线与紧致纤腰修长双腿。"
        plan["shots"][0]["hook"] = "对镜侧身扶镜腿拉出沙漏腰臀弧线"
        plan["shots"][0]["action_json"] = {
            "抖音手机人像动作卡": {
                "拍摄与机位": {
                    "自拍方式与物理": "室内落地镜对镜自拍，左手稳握深灰手机举在胸侧偏外不挡脸，窄黑镜框贴在画左边缘",
                    "景别与四边裁切": "头顶贴近上沿不留空天花，裁至大腿中下段，主轮廓避开右侧与底部界面区",
                    "视角与距离": "平视微仰镜面反射，近中景贴近主体放大腰臀压迫感",
                },
                "色气核心意图": {
                    "第一眼情欲卖点": "极低心形抹胸将饱满上胸与深邃乳沟立体托高，侧身顶胯拉出极致S型腰臀曲线",
                    "最大尺度露肤与反差钩子": "大片冷白肩颈胸口与透肉黑丝大腿根露肤，配细银无底边斯文眼镜拉满禁欲与热辣反差",
                },
                "人物与妆发": {
                    "身份与体态锚点": "严格保持参考角色鹅蛋脸五官、冷白肤色与丰满细腰沙漏身材",
                    "妆面与发丝状态": "深酒红微卷中分长发垂落胸侧，眼下微醺粉腮红，根根分明睫毛配水润粉唇",
                },
                "造型与材质对比": {
                    "上装剪裁、露肤与胸型托举": "暗酒红鱼骨蕾丝极低心形抹胸束腰超短连衣裙，低领紧托饱满爆乳与深长乳沟",
                    "下装、丝袜与腿脚露肤": "荷叶超短裙摆紧贴大腿根，配15D半透黑丝过膝袜轻勒白嫩大腿肉感",
                    "情欲配饰与贴身细节": "鼻梁架银色细框无底边眼镜，细银Y字锁骨链直坠入深沟正中，酒红亮面长美甲",
                    "材质碰撞与紧绷勒肉受力": "细腻暗纹蕾丝碰撞蓬松毛绒滑肩袖套，鱼骨竖排钩扣勒紧纤腰呈现紧绷肉感褶皱",
                },
                "姿态与神态": {
                    "承重支点与大轮廓": "左腿承重微屈右膝，饱满臀胯向后侧顶出清晰S型腰臀大轮廓，双臂让开胸口与腰线",
                    "持机手与空手动作": "左手胸侧握机对镜，右手酒红亮面美甲指尖轻推右侧镜腿",
                    "眼神落点与欲感掌控": "微收下颌从镜片上方斜睨手机屏幕，眼神微醺迷离又带着稳稳拿捏的掌控感",
                    "唇态与微情绪": "饱满水润粉唇微启不笑，私密慵懒又危险的暗夜欲感气场",
                },
                "空间光比与质感": {
                    "真实室内背景与压暗": "关掉室内主灯，暗黑纹理石材墙面与深灰暗柜大面积沉入浓重近黑暗影，无亮白墙与浅色天花",
                    "近距光源与冷白肤质高光": "头顶偏前方一束近距冷白追光集中打亮面部、锁骨、深沟高光与发光冷白大腿",
                    "暗调氛围与色彩反差": "近黑暗底强烈反衬大片冷白肤色与暗酒红蕾丝，银链与镜框泛出细碎高光",
                    "手机原相机暗光质感": "真实手机暗光对镜直出质感，保留细腻皮肤纹理与轻微暗部颗粒",
                    "身材肉感与胸腰腿压迫": "心形低抹胸将饱满上胸与深邃乳沟立体托高，鱼骨收腰勒出极细腰身，半透黑丝大腿与饱满胯线自带强烈视觉压迫感",
                },
            }
        }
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
            [sys.executable, str(compiler), "compile_and_lint", "--session", str(task), "--attachment", hero_file],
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
