"""Local-only reference sessions, anti-library-upload gate, and compact prompt compiler (v11.0.0)."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import secrets
import subprocess
import sys

import history_memory
import image_prompt
import pick_refs as selector

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets" / "references" / "manifest.json"
ROLES = selector.GROUP_FACETS
SLOTS = ("opening", "pose", "wear", "styling", "expression", "light", "background")


def check(cond, message: str) -> None:
    if not cond:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, data, *, overwrite: bool = False) -> None:
    mode = "w" if overwrite else "x"
    with p.open(mode, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def library() -> dict:
    return {r["id"]: r for r in read_json(MANIFEST)}


def eligible(row: dict, role: str) -> bool:
    return all(selector.observation(row, k) for k in ROLES[role])


def luma16_hex(path: Path) -> str | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        with Image.open(path) as im:
            g = im.convert("L").resize((16, 16), Image.Resampling.BILINEAR)
            return bytes(g.getdata()).hex()
    except Exception:
        return None


def luma_distance(a_hex: str, b_hex: str) -> float:
    a = bytes.fromhex(a_hex)
    b = bytes.fromhex(b_hex)
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def verify_attachments_not_library(attachments: list[str], rows: dict) -> None:
    if not attachments:
        return
    lib_paths = {(ROOT / r["file"]).resolve() for r in rows.values()}
    lib_hashes = {r["visual"]["review"]["image_sha256"]: rid for rid, r in rows.items()}
    lib_luma = {
        rid: r["visual"]["review"]["luma16"]
        for rid, r in rows.items()
        if r.get("visual", {}).get("review", {}).get("luma16")
    }
    for raw in attachments:
        p = Path(raw).expanduser().resolve()
        check(p.is_file(), f"附件不存在：{raw}")
        check(p not in lib_paths, f"严禁上传内置图库原图：{raw}")
        h = digest(p.read_bytes())
        check(h not in lib_hashes, f"附件与内置图库 {lib_hashes.get(h)} 完全相同，严禁上传库图：{raw}")
        fp = luma16_hex(p)
        if fp:
            for rid, ref_fp in lib_luma.items():
                if luma_distance(fp, ref_fp) < 8.0:
                    raise ValueError(f"附件与内置图库 {rid} 画面高度近似，严禁上传库图或其变体：{raw}")


def draw(folder: Path, args) -> dict:
    folder.mkdir(exist_ok=True, parents=True)
    session = folder / ".reference-session"
    check(not session.exists(), "已有会话，请沿用本次抽图回执或使用新任务目录")
    check(
        not any((folder / n).exists() for n in ("抽图.json", "观察.json", "设计卡.json")),
        "已有任务文件，禁止覆盖",
    )
    rows = library()
    rng = random.Random(args.seed)
    recent = (
        set(history_memory.recent_excluded_refs(last=args.avoid_recent))
        if args.avoid_recent
        else set()
    )
    recent_vibes = (
        {
            v.casefold()
            for e in history_memory.recent_entries(limit=args.avoid_recent)
            for v in e.get("vibes", [])
        }
        if args.avoid_recent
        else set()
    )
    anchor = getattr(args, "anchor", None)
    if anchor:
        check(anchor in rows and anchor not in args.exclude, "主图编号不存在或已在排除列表")

    selected: list[str] = []
    for role in ROLES:
        pool = [
            r
            for k, r in rows.items()
            if k not in selected
            and k not in args.exclude
            and (not anchor or (k == anchor) == (role == "动作姿态与机位构图"))
            and eligible(r, role)
        ]
        if not pool:
            pool = [r for k, r in rows.items() if k not in selected and k not in args.exclude]
        check(pool, f"{role} 没有可用候选，请检查排除范围和图库")

        def score(r):
            return (
                r["id"] not in recent,
                selector.matches_editorial(r, args.vibe, args.hook, args.palette),
                selector.query_score(r, args.query.split()),
                not selector.has_overused_vibe(r, recent_vibes),
                rng.random(),
            )

        selected.append(max(pool, key=score)["id"])

    for rid in selected:
        src = ROOT / rows[rid]["file"]
        check(
            src.is_file() and digest(src.read_bytes()) == rows[rid]["visual"]["review"]["image_sha256"],
            f"图库原图缺失或已被修改：{rid}",
        )

    session.mkdir(mode=0o700)
    token = secrets.token_hex(16)
    refs = [
        {"id": rid, "role": role, "file": str((ROOT / rows[rid]["file"]).resolve())}
        for role, rid in zip(ROLES, selected)
    ]
    receipt = {
        "version": 11,
        "session_token": token,
        "mode": args.mode,
        "references": refs,
    }
    write_json(session / "draw.json", receipt)
    write_json(
        folder / "抽图.json",
        {
            "mode": args.mode,
            "references": refs,
            "next_step": "亲眼打开候选原图，挑出 1–2 张最强主图，将观察写入 观察.json 后运行 unlock。",
        },
    )
    obs_stub = {
        "hero_refs": [],
        "observations": {},
    }
    write_json(folder / "观察.json", obs_stub)
    return receipt


def verify_draw(folder: Path):
    receipt_path = folder / ".reference-session" / "draw.json"
    check(receipt_path.is_file(), "未找到抽图会话，请先运行 draw")
    receipt = read_json(receipt_path)
    ids = [r["id"] for r in receipt["references"]]
    return receipt, ids, library()


def unlock(folder: Path) -> dict:
    receipt, ids, rows = verify_draw(folder)
    notes_path = folder / "观察.json"
    check(notes_path.is_file(), "缺少 观察.json")
    notes = read_json(notes_path)
    obs = notes.get("observations")
    check(isinstance(obs, dict) and obs, "观察.json 缺少 observations")
    hero_refs = notes.get("hero_refs") or list(obs.keys())
    check(isinstance(hero_refs, list) and 1 <= len(hero_refs) <= len(ids), "hero_refs 须至少选 1 张本轮抽图")
    for rid in hero_refs:
        check(rid in ids, f"hero_refs 中的 {rid} 不在本轮抽图中")
        check(rid in obs, f"缺少主图 {rid} 的观察记录")
    for rid, text in obs.items():
        check(rid in ids, f"observations 中的 {rid} 不在本轮抽图中")
        if isinstance(text, dict):
            text = "；".join(str(v) for v in text.values() if v)
        check(isinstance(text, str), f"{rid} 观察须为文本")
        zh = re.findall(r"[\u4e00-\u9fff]", text)
        check(
            len(zh) >= 10 and not image_prompt.EMPTY_RE.search(text),
            f"{rid} 观察需至少 10 个汉字，写清看到了什么以及为什么勾人",
        )

    video = receipt["mode"] == "video"
    if video:
        shot = {
            "id": "V01",
            "hook": "",
            "slots": dict.fromkeys(SLOTS, ""),
            "video_prompt": "",
        }
    else:
        shot = {
            "id": "P01",
            "hook": "",
            "action_json": image_prompt.schema(),
        }

    plan = {
        "version": 11,
        "session_token": receipt["session_token"],
        "unlock_token": secrets.token_hex(16),
        "mode": receipt["mode"],
        "candidates_opened": ids,
        "hero_refs": hero_refs,
        "observations": obs,
        "alluring_intent": "",
        "shooting_mode": "" if not video else "手机随手拍",
        "profile_prompt": "",
        "reference_rules": [],
        "shots": [shot],
    }
    check(not (folder / "设计卡.json").exists(), "禁止覆盖已有 设计卡.json")
    write_json(
        folder / ".reference-session" / "unlock.json",
        {"token": plan["unlock_token"], "session": plan["session_token"], "hero_refs": hero_refs},
    )
    write_json(folder / "设计卡.json", plan)

    out = {"unlocked": True, "hero_refs": hero_refs, "design_card": str(folder / "设计卡.json")}
    if video:
        raw = subprocess.check_output(
            [sys.executable, str(ROOT / "scripts" / "pick_video_plan.py"), "--refs", "0"],
            text=True,
        )
        out["motion_candidates"] = json.loads(raw).get("candid_video_plan_candidates", [])
    return out


def render_video(shot: dict) -> str:
    slots = shot.get("slots")
    check(isinstance(slots, dict) and set(slots) == set(SLOTS), "视频七槽不全或多出未知字段")
    for key in SLOTS:
        image_prompt.require_text(slots[key], f"slots.{key}", min_units=6)
    text = shot.get("video_prompt") or "".join(slots[k].strip() for k in SLOTS)
    check(all(slots[k].strip() in text for k in SLOTS), "video_prompt 必须包含七槽全部内容")
    check(re.search(r"\d+\s*[—–\-~至到]\s*\d+", text), "视频缺少时间轴（如 0–4秒）")
    return text


def compile_and_lint(folder: Path, attachments: list[str], ratio: str) -> dict:
    receipt, ids, rows = verify_draw(folder)
    verify_attachments_not_library(attachments, rows)

    unlock_path = folder / ".reference-session" / "unlock.json"
    check(unlock_path.is_file(), "请先运行 unlock 解锁设计卡")
    unlock_rec = read_json(unlock_path)
    plan = read_json(folder / "设计卡.json")
    check(
        plan.get("session_token") == receipt["session_token"]
        and plan.get("unlock_token") == unlock_rec["token"],
        "设计卡与当前抽图会话不匹配",
    )
    image_prompt.require_text(plan.get("alluring_intent"), "alluring_intent", min_units=6)
    shots = plan.get("shots")
    check(isinstance(shots, list) and shots, "shots 不能为空")

    written: list[Path] = []
    video = plan.get("mode") == "video"
    for idx, shot in enumerate(shots, 1):
        expected_id = f"{'V' if video else 'P'}{idx:02d}"
        check(shot.get("id") == expected_id, f"第 {idx} 项 id 须为 {expected_id}")
        image_prompt.require_text(shot.get("hook"), f"{expected_id}.hook", min_units=4)
        if video:
            content = render_video(shot)
            out_path = folder / f"{expected_id}.txt"
        else:
            content = image_prompt.render(plan, shot, ratio=ratio)
            out_path = folder / f"{expected_id}.md"
        out_path.write_text(content, encoding="utf-8")
        written.append(out_path)

    lint_cmd = [sys.executable, str(ROOT / "scripts" / "lint_prompt.py")]
    if video:
        lint_cmd += ["--mode", "video"]
    lint_cmd += [str(p) for p in written]
    res = subprocess.run(lint_cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise ValueError(f"lint_prompt 校验未通过：\n{res.stdout}\n{res.stderr}".strip())

    return {
        "ok": True,
        "mode": plan["mode"],
        "files": [str(p) for p in written],
        "lint": res.stdout.strip(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="dy-girl v11.0.0 session & prompt compiler")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_draw = sub.add_parser("draw")
    p_draw.add_argument("--blind", action="store_true")
    p_draw.add_argument("--mode", choices=("image", "video"), default="image")
    p_draw.add_argument("--session", required=True, type=Path)
    p_draw.add_argument("--avoid-recent", type=int, default=3)
    p_draw.add_argument("--query", default="")
    p_draw.add_argument("--vibe", default="")
    p_draw.add_argument("--hook", default="")
    p_draw.add_argument("--palette", default="")
    p_draw.add_argument("--anchor", default=None)
    p_draw.add_argument("--exclude", nargs="*", default=[])
    p_draw.add_argument("--seed", type=int, default=None)

    p_unlock = sub.add_parser("unlock")
    p_unlock.add_argument("--session", required=True, type=Path)

    p_comp = sub.add_parser("compile_and_lint")
    p_comp.add_argument("--session", required=True, type=Path)
    p_comp.add_argument("--attachment", action="append", default=[])
    p_comp.add_argument("--ratio", default="9:16")

    args = parser.parse_args()
    try:
        if args.cmd == "draw":
            res = draw(args.session, args)
        elif args.cmd == "unlock":
            res = unlock(args.session)
        else:
            res = compile_and_lint(args.session, args.attachment, args.ratio)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
