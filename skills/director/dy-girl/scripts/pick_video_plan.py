#!/usr/bin/env python3
"""Draw curated dy-girl visual references AND physical candid-video camera/rhythm anchors.

Usage:
    python3 scripts/pick_video_plan.py [--query KEYWORD] [--plans 3] [--refs N] [--seed INT]

Rules:
- NO hardcoded wardrobe/accessory "safe answers": styling, accessories, and rich poses MUST be
  learned directly by opening and analyzing the drawn dy-girl reference images.
- Walking requires a clear path for both subject and operator. User constraints override suggestions.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

ARCHETYPES = [
    {
        "mode": "高角度俯拍·实图丰富姿态入画（严格从选中实图学具体姿态：如跪坐、低蹲、侧卧、俯趴、抱腿或椅靠，绝不退化成干站/干坐）",
        "rhythm": "快甩反差型（0–1.5s 从实图局部/裙腿快速甩镜入画带动态模糊 → 中段顺手小动作 → 结尾钩子）",
        "face": True,
        "openings": [
            "贴裙/扫腿猛甩上抬（0–1.5s 极近掠过实图同款姿态的腿部或裙摆，手腕干脆猛地一甩落位高俯拍）",
            "局部极近拉远定格（0–1.5s 从领口/腰身细节极近起幅，手腕利落外拉半臂定格）",
            "举机调角切入（0–1.5s 刚举起手机手腕微倾找好角度，随即呈现完整姿态与线条）",
        ],
        "spaces": ["dark_private", "bright_indoor", "home_corner"],
        "actions": "从选中实图的身体支点与姿态延伸 1–2 个自然微动（如调整撑床/撑膝重心、理平衣摆裙褶、微转肩颈、自然换腿交叠等，禁止每条都拨头发）",
    },
    {
        "mode": "快扫腿到脸两段式（前 1.8s 从实图腿足/鞋袜快速上扫过腰臀胸，后段稳在近脸互动）",
        "rhythm": "快扫定格型（前段 1.8s 利落快扫，后段稳住给眼神，拒绝 6 秒匀速慢爬）",
        "face": True,
        "openings": [
            "低位腿足快扫上移（0–1.8s 从实图的交叠长腿、过膝袜或蹲坐腿线快速上扫至面部）",
        ],
        "spaces": ["dark_private", "bright_indoor", "home_corner"],
        "actions": "按实图姿态做 1 个利落身体/衣物细节动作（如微调脚踝/膝盖重心、指尖顺抚腰侧或裙边，随即抬眼）",
    },
    {
        "mode": "下巴以下无脸局部沉浸（全程裁切在下颌下方，胸腰裙袜占满竖屏，彻底零假脸风险）",
        "rhythm": "状态流沉浸型（第 0 秒直接处于实图同款坐/卧/蹲/靠姿态中，靠手持微晃与手部顺手动作推进）",
        "face": False,
        "openings": [
            "贴身俯拍直入（第 0 秒即高角度近距俯视胸腰与下装留白，随呼吸与手持自然微晃）",
            "局部极近微拉（0–1.5s 从腰腹或裙摆极近处略微拉高半尺，完整纳入身段）",
        ],
        "spaces": ["dark_private", "bright_indoor", "home_corner"],
        "actions": "结合实图穿搭做 1–2 个真实生活小动作（如理平衣摆、轻拉包带/腰带、调整坐卧腿部姿势）",
    },
    {
        "mode": "户外边走边拍·胸腰律动（仅限户外真实街景/海边/林荫道！手持前置对准锁骨至下装，不露整脸）",
        "rhythm": "一气呵成行进型（全程在户外自然迈步走动，靠真实步伐颠簸与风吹动态抓人）",
        "face": False,
        "openings": [
            "户外行进颠簸直入（第 0 秒人已在户外自然迈步走动中，镜头随步伐真实上下微颠，本候选采用户外行进）",
        ],
        "spaces": ["outdoor_street"],
        "actions": "随户外步伐自然摆臂，顺手扶一下肩带/包带或轻拽衣摆（路径与持机关系按实际场景核对）",
    },
    {
        "mode": "户外边走边拍·高俯怼脸（仅限户外海边/街头/露台！背景真实流动后退、发丝随自然风微动）",
        "rhythm": "鲜活行进互动型（户外边走边晃 + 低头/偏头再抬眼给表情钩子）",
        "face": True,
        "openings": [
            "户外行进转镜入画（第 0–1.5s 在户外边走边把手机从胸腰外套/罩衫处转腕抬高至高俯拍脸）",
            "户外行进颠簸直入（第 0 秒已在户外林荫道/海边走动中，阳光与微风真实流动）",
        ],
        "spaces": ["outdoor_street"],
        "actions": "边走边随自然风微偏头或换手调整顺光角度，肩膀随步伐自然轻晃",
    },
    {
        "mode": "床铺/沙发慵懒侧卧或俯趴漫游（半靠枕头、斜躺扶手或俯身趴卧，手机在斜上方近距微倾微移）",
        "rhythm": "私密近距互动型（手机调角度微倾 + 顺手撑卧微调 + 贴近锁镜）",
        "face": True,
        "openings": [
            "举机调角切入（0–1.5s 刚举起手机手腕微倾找最显脸小与肩颈曲线的角度）",
            "前景掠过开场（0–1.5s 手臂或床被边缘在镜头前轻晃掠过，露出斜卧/俯趴的主体）",
        ],
        "spaces": ["dark_private", "bright_indoor"],
        "actions": "利用床面/沙发支撑点做微调（如单肘换撑、下颌轻靠枕面/手背、手机拉近半尺）",
    },
    {
        "mode": "对镜全身/中全身曲线流转（室内落地镜前手机稳握胸侧不挡整脸，换重心微侧身或低蹲展现 S 曲线）",
        "rhythm": "对镜换角流转型（点录制退步/蹲定 + 换脚顶胯微转 + 抬眸锁镜）",
        "face": True,
        "openings": [
            "刚点录制退半步（0–1.5s 在镜前轻快退半步站定或蹲定在光区里，手机稳握胸侧不挡脸）",
            "对镜胸侧握机微转切入（开场即换脚切换重心顶出胯线，带出正侧轮廓）",
        ],
        "spaces": ["dark_private", "bright_indoor", "home_corner"],
        "actions": "按实图对镜姿势做重心与支点切换（如顶胯微侧 30°、单手撑膝或轻搭腰胯、手腕微调镜面角度）",
    },
]

SPACE_LABELS = {
    "dark_private": "室内微暗私密光（深夜卧室床边 / 微暗衣帽间 / 门廊斜光，房子暗人亮，写清位移和支撑）",
    "bright_indoor": "室内明亮柔和自然光（白纱窗帘侧光卧室 / 午后试衣间 / 浅灰客厅；位移按实际空间与用户要求设计）",
    "home_corner": "室内居家生活角落（皮质椅 / 玄关镜旁 / 床尾长毛地毯 / 窗台矮榻；位移按实际空间与用户要求设计）",
    "outdoor_street": "户外真实自然/街景空间（海边椰林沙滩 / 露台晴空日光 / 树荫街道 / 商业街外景——可将实图穿搭穿出门拍边走边拍）",
}

FACE_HOOKS = [
    "冷艳掌控直视（先垂眸扫一眼屏幕，再微微抬下巴眨眼抬眸直视镜头，传递“我知道你在看哪”的拿捏感）",
    "最后 1.5 秒坏姐姐轻勾唇（前段清冷松弛，收尾单侧唇角极轻微勾起似笑非笑，带一点戏谑审视）",
    "指尖搭拉链/衣摆似拉未拉（手指轻触领口、拉链头或袜口边缘似拉未拉制造极致遐想，抬眼钩住镜头）",
    "俏皮甜辣单眼 Wink（自然偏头后抬眼看镜头，干脆利落单眼一眨互动，带一点小恶魔反差）",
    "慵懒微醺松弛感（眼神柔和微迷离，自然眨眼、水润唇微松微合，锁骨与唇面在微光下透出体温感）",
    "清冷无辜仰望反差（高俯拍下大眼微仰直视镜头，无辜迷离眼神与热辣身段线条形成极致反差）",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", action="store_true",
                        help="Omit text observations so the agent must visually inspect original image files")
    parser.add_argument("--query", default="", help="Optional keyword passed to pick_refs.py (soft-boosted in 6-facet draw)")
    parser.add_argument("--vibe", action="append", default=[], help="Optional vibe filter passed to pick_refs.py")
    parser.add_argument("--hook", action="append", default=[], help="Optional hook filter passed to pick_refs.py")
    parser.add_argument("--palette", default="", help="Optional palette filter passed to pick_refs.py")
    parser.add_argument("--avoid-recent", type=int, default=0, metavar="N",
                        help="Auto-exclude references used in the last N shoots from global history")
    parser.add_argument("--history", default=None, help="Override global history path for --avoid-recent")
    parser.add_argument("--plans", type=int, default=3, help="Number of orthogonal video plans to draw")
    parser.add_argument("--refs", type=int, help="Explicit candidates per pool; default draws one per visual facet. Use 0 for plans only")
    parser.add_argument("--seed", type=int, default=None, help="Optional RNG seed")
    args = parser.parse_args()
    if args.refs is not None and args.refs < 0:
        parser.error("--refs must be nonnegative")

    seed = args.seed if args.seed is not None else random.SystemRandom().randint(1, 999_999_999)
    rng = random.Random(seed)

    ref_data = {}
    if args.refs != 0:
        pick_cmd = [sys.executable, str(ROOT / "scripts" / "pick_refs.py"), "--video", "--seed", str(seed)]
        if args.refs is not None:
            pick_cmd.extend(["--limit", str(args.refs)])
        else:
            pick_cmd.append("--group")
        if args.brief:
            pick_cmd.append("--brief")
        if args.query:
            pick_cmd.extend(["--query", args.query])
        for v in args.vibe:
            pick_cmd.extend(["--vibe", v])
        for h in args.hook:
            pick_cmd.extend(["--hook", h])
        if args.palette:
            pick_cmd.extend(["--palette", args.palette])
        if args.avoid_recent > 0:
            pick_cmd.extend(["--avoid-recent", str(args.avoid_recent)])
        if args.history:
            pick_cmd.extend(["--history", args.history])
        res = subprocess.run(pick_cmd, capture_output=True, text=True, check=True)
        ref_data = json.loads(res.stdout)

    k = max(1, min(args.plans, len(ARCHETYPES)))
    chosen_archetypes = rng.sample(ARCHETYPES, k)
    face_hooks = rng.sample(FACE_HOOKS, min(k, len(FACE_HOOKS)))

    plans = []
    used_spaces: set[str] = set()
    for idx, arch in enumerate(chosen_archetypes):
        avail_spaces = [s for s in arch["spaces"] if s not in used_spaces] or arch["spaces"]
        space_key = rng.choice(avail_spaces)
        used_spaces.add(space_key)

        if arch["face"]:
            hook = face_hooks[idx % len(face_hooks)]
        else:
            hook = "不露脸时按裁切与镜面遮挡，用支点、手势和身体朝向收尾。"

        plans.append(
            {
                "plan_id": f"V{idx + 1}",
                "rhythm_type": arch["rhythm"],
                "opening": rng.choice(arch["openings"]),
                "camera_trajectory": arch["mode"],
                "space_lighting": SPACE_LABELS[space_key],
                "action_guidance": arch["actions"],
                "ending_hook": hook,
                "review": "节奏仅供选择。主图决定视点和支点，关键帧检查身材展示、轮廓和衣物覆盖，画外不臆造眼神。",
            }
        )

    draw_roles = {row.get("role"): row["id"] for row in ref_data.get("references", [])}
    if {"场景与环境", "动作姿态与机位构图"}.issubset(draw_roles):
        for plan in plans:
            plan["pose_camera_ref"] = draw_roles["动作姿态与机位构图"]
            plan["scene_ref"] = draw_roles["场景与环境"]
            plan["space_lighting"] = f"从 {plan['scene_ref']} 的空间、背景和现场光延展。"

    output = {
        "seed": seed,
        "director_guide": str(ROOT / "references" / "video-method.md"),
        "hard_rules": [
            "禁止「安全高分标准答案」：不要从任何预设模板抄衣服/配饰/动作！先打开本次适用的用户参考或库图，直接从实图里学习具体穿搭层次、配饰、身体重心与丰富姿态（跪坐、低蹲、侧卧、俯趴、抱腿、倚靠等）。",
            "六图各有文字贡献。节奏候选仅供延展，运镜与动作必须适配同源姿态和视点，场景和光源从环境图读取；保留手机拍摄质感。",
            "明确成年角色按共用审美标准安排身材展示。全程保持关键部位完整不透，核对运动中的衣缘、裁切和支点。",
            "拍法、路径与空间：优先采用用户指定的拍法与位移。室内外均核对实际空间、持机方和动作是否相容。",
            "用户未指定时采用随手拍、自然节奏与约 8 秒。单镜用 single-shot-prompt，多镜用 multi-shot-prompt。",
        ],
        "candid_video_plan_candidates": plans,
        "visual_reference_candidates": {
            "reference_status": ref_data.get("reference_status", "skipped"),
            "references": ref_data.get("references", []),
            "missing_roles": ref_data.get("missing_roles", []),
            "next_steps": ref_data.get("next_steps", []),
            "scene_atmosphere_candidates": ref_data.get("scene_atmosphere_candidates", []),
            "pose_styling_candidates": ref_data.get("pose_styling_candidates", []),
        },
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
