"""Teaching drafts are full prompts, not runtime defaults or verified outputs."""
import unittest
from pathlib import Path

import image_prompt as ip
import lint_prompt as lint

EXAMPLES = Path(__file__).resolve().parents[1] / "references/examples"


class Examples(unittest.TestCase):
    def test_documents(self):
        for code in "ABCDEFGH":
            with self.subTest(case=code):
                folder = EXAMPLES / "experimental" / code
                self.assertEqual([p.name[:2] for p in sorted(folder.glob("*.md"))],
                                 ["01", "02", "03", "04", "05", "06"])
                text = (folder / "05-完整生图提示词.md").read_text()
                self.assertIn(ip.NO_REFS, text)
                body = ip.read_document(text)
                self.assertEqual(len(body), 8)
                self.assertEqual(len(list(ip.field_values(body))) + 1, 98)
                failures, _ = lint.lint_image("。".join(ip.values(body)), strict=True)
                self.assertEqual(failures, [])
                self.assertIn("未生图", next(folder.glob("06-*.md")).read_text())

    def test_contrast_does_not_require_an_accessory(self):
        text = "手机拍摄，左侧窗光映亮浅灰背景。高领针织贴合腰线，黑色缎面收腰。手掌后撑，肩线斜向镜头，眼睛主动直视镜头。"
        errors, warnings = lint.lint_image(text, strict=True)
        self.assertFalse(any("反差" in item or "缺少高辨识度" in item for item in errors + warnings))
