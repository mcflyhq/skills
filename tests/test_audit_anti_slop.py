import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills" / "ai-anti-slop" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import audit_anti_slop as auditor  # noqa: E402


class AuditAntiSlopTests(unittest.TestCase):
    def test_swift_detects_all_14_violation_categories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            views = root / "Views"
            views.mkdir(parents=True)
            (views / "SloppyView.swift").write_text(
                """
import SwiftUI

struct BadShape: Shape {
    func path(in rect: CGRect) -> Path { Path() }
}

struct SloppyView: View {
    var body: some View {
        VStack {
            Text("Hello — world")
                .font(.custom("Inter", size: 15))
                .fontWeight(.semibold)
            Text("Serif")
                .font(.custom("Instrument Serif", size: 10))
            Text("Geist")
                .font(.custom("Geist", size: 12))
            Text("Code")
                .font(.system(size: 12, design: .monospaced))
            Divider()
            Capsule()
                .fill(Color(hex: "111111"))
                .overlay(Capsule().strokeBorder(Color.blue, lineWidth: 1))
            Canvas { _, _ in }
        }
        .animation(.spring(), value: 1)
        .foregroundStyle(Color(hex: "222222"))
        .background(Color(hex: "333333"))
        .tint(Color(hex: "444444"))
        .overlay(Color(hex: "555555"))
        .overlay(Color(hex: "666666"))
    }
}
""",
                encoding="utf-8",
            )

            findings, meta = auditor.audit_swift_files(
                root,
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )

            self.assertEqual(meta["files_scanned"], 1)
            self.assertFalse(meta["ui_scope_fallback"])
            for rule in auditor.RULES_ORDER:
                self.assertGreater(
                    len(findings.get(rule, [])),
                    0,
                    f"Expected rule {rule} to trigger at least once",
                )

    def test_swift_brand_files_and_scopes_allow_logos_while_enforcing_chrome(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".antislop.json").write_text(
                json.dumps(
                    {
                        "allowed_hex": ["09090B", "161619", "F2F2F4", "4EBE96", "F05D72"],
                        "brand_files": ["**/BrandIcons.swift"],
                        "brand_color_scopes": {
                            "**/ChainGrid.swift": ["struct ChainGridIcon"]
                        },
                        "chart_shapes": ["DiagonalStripeShape"],
                    }
                ),
                encoding="utf-8",
            )
            views = root / "Views"
            views.mkdir()
            (views / "BrandIcons.swift").write_text(
                """
import SwiftUI

struct BrandLogo: View {
    var body: some View {
        Canvas { ctx, _ in
            ctx.stroke(Path(), with: .color(.white), style: StrokeStyle(lineWidth: 2))
        }
        .background(Color(red: 0.9, green: 0.5, blue: 0.1))
    }
}
""",
                encoding="utf-8",
            )
            (views / "ChainGrid.swift").write_text(
                """
import SwiftUI

struct ChainGridIcon: View {
    var body: some View {
        Circle().fill(Color(red: 0.2, green: 0.5, blue: 0.9))
    }
}

struct CleanCard: View {
    var body: some View {
        Text("Portfolio")
            .font(.system(size: 14, weight: .bold))
            .foregroundStyle(Color(hex: "F2F2F4"))
            .background(Color(hex: "161619"))
    }
}
""",
                encoding="utf-8",
            )
            (views / "StripeShape.swift").write_text(
                """
import SwiftUI

struct DiagonalStripeShape: Shape {
    func path(in rect: CGRect) -> Path { Path() }
}
""",
                encoding="utf-8",
            )

            cfg = auditor.load_config(root, None)
            findings, _ = auditor.audit_swift_files(
                root,
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex={auditor.normalize_hex(h) for h in cfg["allowed_hex"]},
                brand_files=set(cfg["brand_files"]),
                brand_color_scopes=cfg["brand_color_scopes"],
                chart_shapes=auditor.DEFAULT_CHART_SHAPES | set(cfg["chart_shapes"]),
                scope="ui",
            )
            total = sum(len(v) for v in findings.values())
            self.assertEqual(total, 0, f"Unexpected violations: {dict(findings)}")

    def test_swift_fallback_when_default_ui_dirs_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "Sources"
            pkg.mkdir()
            (pkg / "CleanBadge.swift").write_text(
                """
import SwiftUI

struct CleanBadge: View {
    var body: some View {
        Text("Ok")
            .font(.system(size: 12, weight: .regular))
    }
}
""",
                encoding="utf-8",
            )

            findings, meta = auditor.audit_swift_files(
                root,
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertTrue(meta["ui_scope_fallback"])
            self.assertEqual(meta["files_scanned"], 1)
            self.assertEqual(sum(len(v) for v in findings.values()), 0)

    def test_web_detects_violations_and_allows_brand_svg_logos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "styles.css").write_text(
                """
body {
  font-family: 'Inter', monospace;
  font-size: 10px;
  font-weight: 500;
  color: #111111;
  background: #222222;
  border: 1px solid #333333;
  transition: opacity 0.2s ease;
}
.h1 { font-size: 13px; color: #444444; }
.h2 { font-size: 16px; color: #555555; }
.h3 { font-size: 20px; color: #666666; }
.h4 { font-size: 28px; }
""",
                encoding="utf-8",
            )
            (root / "page.tsx").write_text(
                """
export function Page() {
  return (
    <div className="rounded-full border-zinc-800 font-semibold text-[11px]">
      <span>Instrument Serif &mdash; Geist</span>
      <hr />
      <svg viewBox="0 0 24 24">
        <path d="M0 0" /><path d="M1 1" /><path d="M2 2" /><path d="M3 3" /><path d="M4 4" />
      </svg>
    </div>
  );
}
""",
                encoding="utf-8",
            )
            logos = root / "logos"
            logos.mkdir()
            (logos / "tokenLogo.tsx").write_text(
                """
export function TokenLogo() {
  return (
    <svg viewBox="0 0 24 24" fill="#F7931A">
      <path d="M0 0" /><path d="M1 1" /><path d="M2 2" /><path d="M3 3" /><path d="M4 4" />
    </svg>
  );
}
""",
                encoding="utf-8",
            )

            findings, meta = auditor.audit_web_files(
                root,
                allowed_sizes=None,
                allowed_hex=None,
                brand_files={"logos/*"},
            )
            self.assertEqual(meta["files_scanned"], 3)
            for rule in auditor.RULES_ORDER:
                self.assertGreater(
                    len(findings.get(rule, [])),
                    0,
                    f"Expected web rule {rule} to trigger",
                )
            # Ensure brand logo file SVG/hex was exempted
            self.assertFalse(
                any("tokenLogo.tsx" in sample for vals in findings.values() for sample in vals)
            )


if __name__ == "__main__":
    unittest.main()
