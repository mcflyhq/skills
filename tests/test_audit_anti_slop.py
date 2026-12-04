import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills" / "ai-anti-slop" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import audit_anti_slop as auditor  # noqa: E402


class AuditAntiSlopTests(unittest.TestCase):
    def test_swift_strict_flat_detects_all_14_categories(self) -> None:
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
            Text("Hover to inspect")
                .foregroundStyle(Color.white.opacity(0.30))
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
                profile="strict-flat",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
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

    def test_swift_balanced_preserves_glass_hairlines_dividers_and_charts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".antislop.json").write_text(
                json.dumps(
                    {
                        "profile": "balanced",
                        "allowed_hex": ["000000", "0C0C0C", "F2F2F4", "4EBE96", "F05D72"],
                        "brand_files": ["**/BrandIcons.swift"],
                        "brand_color_scopes": {
                            "**/ChainGrid.swift": ["struct ChainGridIcon"]
                        },
                        "chart_files": ["**/TimelineCanvas.swift"],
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

struct GlassStageCard: View {
    var body: some View {
        VStack {
            Text("Portfolio")
                .font(.system(size: 14, weight: .bold))
                .foregroundStyle(Color(hex: "F2F2F4"))
            Rectangle()
                .fill(Color.white.opacity(0.08))
                .frame(height: 1)
            Text("$12,840")
                .font(.system(size: 20, weight: .bold))
                .monospacedDigit()
        }
        .background(Color(hex: "0C0C0C"))
        .overlay(
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(Color.white.opacity(0.08), lineWidth: 1)
        )
    }
}
""",
                encoding="utf-8",
            )
            (views / "TimelineCanvas.swift").write_text(
                """
import SwiftUI

struct DiagonalStripeShape: Shape {
    func path(in rect: CGRect) -> Path { Path() }
}

struct TimelineCanvas: View {
    var body: some View {
        Canvas { _, _ in }
    }
}
""",
                encoding="utf-8",
            )

            cfg = auditor.load_config(root, None)
            findings, _ = auditor.audit_swift_files(
                root,
                profile=cfg["profile"],
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex={auditor.normalize_hex(h) for h in cfg["allowed_hex"]},
                brand_files=set(cfg["brand_files"]),
                brand_color_scopes=cfg["brand_color_scopes"],
                chart_files=set(cfg["chart_files"]),
                chart_shapes=auditor.DEFAULT_CHART_SHAPES | set(cfg["chart_shapes"]),
                scope="ui",
            )
            total = sum(len(v) for v in findings.values())
            self.assertEqual(total, 0, f"Unexpected violations: {dict(findings)}")

    def test_swift_balanced_still_catches_slop_fonts_pills_weights_and_motion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            views = root / "Views"
            views.mkdir()
            (views / "BadCard.swift").write_text(
                """
import SwiftUI

struct BadCard: View {
    var body: some View {
        Text("Tag")
            .font(.system(size: 13, weight: .semibold))
            .background(Capsule())
            .animation(.easeOut, value: true)
    }
}
""",
                encoding="utf-8",
            )
            findings, _ = auditor.audit_swift_files(
                root,
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertGreater(len(findings["no_pills"]), 0)
            self.assertGreater(len(findings["no_animations"]), 0)
            self.assertGreater(len(findings["only_regular_bold"]), 0)
            self.assertGreater(len(findings["max_4_type_scales"]), 0)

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
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertTrue(meta["ui_scope_fallback"])
            self.assertEqual(meta["files_scanned"], 1)
            self.assertEqual(sum(len(v) for v in findings.values()), 0)

    def test_web_strict_and_balanced_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "styles.css").write_text(
                """
body {
  font-family: 'Inter', monospace;
  font-size: 10px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.30);
  background: #222222;
  border: 1px solid #333333;
  transition: opacity 0.2s ease;
}
.h0 { color: #111111; }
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
      <span>Hover to inspect</span>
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

            strict_findings, meta = auditor.audit_web_files(
                root,
                profile="strict-flat",
                allowed_sizes=None,
                allowed_hex=None,
                brand_files={"logos/*"},
            )
            self.assertEqual(meta["files_scanned"], 3)
            for rule in auditor.RULES_ORDER:
                self.assertGreater(
                    len(strict_findings.get(rule, [])),
                    0,
                    f"Expected web strict-flat rule {rule} to trigger",
                )
            self.assertFalse(
                any("tokenLogo.tsx" in sample for vals in strict_findings.values() for sample in vals)
            )

    def test_swift_balanced_allows_obsidian_neutrals_and_flags_third_chromatic_color(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            views = root / "Views"
            views.mkdir()
            (views / "ObsidianSurface.swift").write_text(
                """
import SwiftUI

struct CustomBadgeShape: Shape {
    func path(in rect: CGRect) -> Path { Path() }
}

extension View {
    func ctaGradientBorder() -> some View { self }
}

struct ObsidianSurface: View {
    let isMonospaced: Bool = false

    var body: some View {
        VStack {
            Text("Title")
                .font(.system(size: 14, weight: .bold))
                .foregroundStyle(Color(hex: "F1F1F3"))
            Text("Gain")
                .font(.system(size: 12, weight: .regular))
                .foregroundStyle(Color(hex: "4EBE96"))
            Text("Loss")
                .font(.system(size: 12, weight: .regular))
                .foregroundStyle(Color(hex: "F05D72"))
        }
        .background(Color(hex: "0B0B0D"))
        .overlay(Color(hex: "111114"))
    }
}
""",
                encoding="utf-8",
            )

            clean_findings, _ = auditor.audit_swift_files(
                root,
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertEqual(sum(len(v) for v in clean_findings.values()), 0, f"Unexpected: {dict(clean_findings)}")

            (views / "ThirdColor.swift").write_text(
                """
import SwiftUI

struct ThirdColor: View {
    var body: some View {
        Text("Extra")
            .font(.title3.bold())
            .foregroundStyle(Color(hex: "FFAA00"))
            .ctaGradientBorder()
    }
}
""",
                encoding="utf-8",
            )

            flagged, _ = auditor.audit_swift_files(
                root,
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertGreater(len(flagged["max_2_colors_3_shades"]), 0)
            self.assertGreater(len(flagged["max_4_type_scales"]), 0)
            self.assertGreater(len(flagged["no_borders"]), 0)

    def test_v3_filler_copy_and_low_contrast_text_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            views = root / "Views"
            views.mkdir()
            (views / "AccessibleSurface.swift").write_text(
                """
import SwiftUI

struct AccessibleSurface: View {
    var body: some View {
        VStack {
            Text("Keys stay locally in macOS Keychain.")
                .font(.system(size: 12, weight: .regular))
                .foregroundStyle(Color.white.opacity(0.56))
        }
    }
}
""",
                encoding="utf-8",
            )
            clean_findings, _ = auditor.audit_swift_files(
                root,
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertEqual(len(clean_findings["no_filler_copy"]), 0)
            self.assertEqual(len(clean_findings["no_low_contrast_text"]), 0)

            (views / "DimFiller.swift").write_text(
                """
import SwiftUI

struct DimFiller: View {
    var body: some View {
        Text("Tap to inspect")
            .font(.system(size: 12, weight: .regular))
            .foregroundStyle(Color.white.opacity(0.32))
    }
}
""",
                encoding="utf-8",
            )
            bad_findings, _ = auditor.audit_swift_files(
                root,
                profile="balanced",
                ui_dirs=auditor.DEFAULT_SWIFT_UI_DIRS,
                allowed_sizes=auditor.DEFAULT_ALLOWED_SWIFT_SIZES,
                allowed_hex=None,
                brand_files=set(),
                brand_color_scopes={},
                chart_files=set(),
                chart_shapes=set(auditor.DEFAULT_CHART_SHAPES),
                scope="ui",
            )
            self.assertGreater(len(bad_findings["no_filler_copy"]), 0)
            self.assertGreater(len(bad_findings["no_low_contrast_text"]), 0)

        with tempfile.TemporaryDirectory() as tmp:
            web_root = Path(tmp)
            (web_root / "card.tsx").write_text(
                '<div className="text-white/30">Click to inspect</div>\n',
                encoding="utf-8",
            )
            web_findings, _ = auditor.audit_web_files(
                web_root,
                profile="balanced",
                allowed_sizes=None,
                allowed_hex=None,
                brand_files=set(),
            )
            self.assertGreater(len(web_findings["no_filler_copy"]), 0)
            self.assertGreater(len(web_findings["no_low_contrast_text"]), 0)


if __name__ == "__main__":
    unittest.main()
