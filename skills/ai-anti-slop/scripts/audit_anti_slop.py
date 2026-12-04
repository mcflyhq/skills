#!/usr/bin/env python3
"""
Anti-Slop UI Auditor (SwiftUI/AppKit + Web CSS/HTML/TSX/JSX)

Supports two profiles:
  - balanced (default): Strips Inter/Instrument Serif/Geist, monospace UI fonts,
    em-dashes, Capsule/pill soup, flashy gradient/glow borders, decorative
    animations, >2 font weights, >4 type scales, sub-12pt micro text, and >5 UI
    chrome colors while preserving glassmorphism, structural 1px hairlines,
    column dividers, quiet card/input borders, brand assets, and data charts.
  - strict-flat: Also forbids all borders, all dividers, and non-brand Canvas/SVGs.
"""

from __future__ import annotations

import argparse
import collections
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


DEFAULT_ALLOWED_SWIFT_SIZES = {"12", "14", "20", "32"}
DEFAULT_MAX_SIZE_COUNT = 4
DEFAULT_MAX_HEX_COUNT = 5
DEFAULT_MAX_CHROMATIC_COLORS = 2

DEFAULT_CHART_SHAPES = {
    "TimeSeriesShape",
    "TimeSeriesFillShape",
    "SparklineShape",
    "SparklineFillShape",
}

DEFAULT_SWIFT_UI_DIRS = (
    "App/",
    "Core/Design/",
    "Core/Theme/",
    "Core/Animation/",
    "Features/",
    "Views/",
    "UI/",
    "Components/",
)

RULES_ORDER = [
    "no_inter",
    "no_instrument_serif",
    "no_geist",
    "no_monospace",
    "no_em_dash",
    "no_pills",
    "no_borders",
    "no_animations",
    "no_complex_line_art",
    "no_micro_text",
    "only_regular_bold",
    "max_4_type_scales",
    "max_2_colors_3_shades",
    "no_dividers",
    "no_filler_copy",
    "no_low_contrast_text",
]


def normalize_hex(raw: str) -> str:
    hx = raw.strip().lstrip("#").upper()
    if len(hx) == 3:
        return "".join(ch * 2 for ch in hx)
    return hx


def is_neutral_shade_hex(hx: str) -> bool:
    """Return True for achromatic grays and dark obsidian neutral elevation hexes."""
    core = hx[:6] if len(hx) >= 6 else hx
    if len(core) != 6:
        return False
    try:
        r = int(core[0:2], 16)
        g = int(core[2:4], 16)
        b = int(core[4:6], 16)
    except ValueError:
        return False
    return (max(r, g, b) - min(r, g, b) <= 16) or (r <= 36 and g <= 36 and b <= 36)


def _record_hex_match(
    hx: str,
    loc: str,
    *,
    profile: str,
    allowed_hex: Optional[Set[str]],
    observed_hex: collections.Counter[str],
    observed_chromatic_hex: collections.Counter[str],
    hex_occurrences: Dict[str, List[str]],
    chromatic_hex_occurrences: Dict[str, List[str]],
    findings: Dict[str, List[str]],
) -> None:
    observed_hex[hx] += 1
    hex_occurrences[hx].append(f"{loc}: hex #{hx}")
    is_neutral = is_neutral_shade_hex(hx)
    if not is_neutral:
        observed_chromatic_hex[hx] += 1
        chromatic_hex_occurrences[hx].append(f"{loc}: chromatic hex #{hx}")
    if allowed_hex is not None and hx not in allowed_hex:
        if profile != "balanced" or not is_neutral:
            findings["max_2_colors_3_shades"].append(f"{loc}: non-canonical hex #{hx}")


def _apply_hex_budget(
    *,
    profile: str,
    allowed_hex: Optional[Set[str]],
    max_hex_count: int,
    observed_hex: collections.Counter[str],
    observed_chromatic_hex: collections.Counter[str],
    hex_occurrences: Dict[str, List[str]],
    chromatic_hex_occurrences: Dict[str, List[str]],
    findings: Dict[str, List[str]],
) -> None:
    if allowed_hex is not None:
        return
    if profile == "balanced":
        if len(observed_chromatic_hex) > DEFAULT_MAX_CHROMATIC_COLORS:
            kept = {hx for hx, _ in observed_chromatic_hex.most_common(DEFAULT_MAX_CHROMATIC_COLORS)}
            for hx, locs in chromatic_hex_occurrences.items():
                if hx not in kept:
                    findings["max_2_colors_3_shades"].extend(locs)
    elif len(observed_hex) > max_hex_count:
        kept = {hx for hx, _ in observed_hex.most_common(max_hex_count)}
        for hx, locs in hex_occurrences.items():
            if hx not in kept:
                findings["max_2_colors_3_shades"].extend(locs)


def normalize_size(raw: str) -> str:
    s = raw.strip().lower()
    if s.endswith("pt"):
        s = s[:-2]
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", s):
        return s.rstrip("0").rstrip(".") if "." in s else s
    if s.endswith("px"):
        num = s[:-2]
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", num):
            num = num.rstrip("0").rstrip(".") if "." in num else num
        return f"{num}px"
    return s


def matches_any_glob(rel: str, patterns: Iterable[str]) -> bool:
    for pat in patterns:
        p = pat.strip().replace("\\", "/").lstrip("./")
        if not p:
            continue
        if rel == p or fnmatch.fnmatch(rel, p):
            return True
        if p.startswith("**/") and (rel == p[3:] or fnmatch.fnmatch(rel, p[3:])):
            return True
    return False


def matching_scope_markers(rel: str, scope_map: Dict[str, List[str]]) -> Tuple[str, ...]:
    markers: List[str] = []
    for pat, decls in scope_map.items():
        if matches_any_glob(rel, (pat,)):
            markers.extend(decls)
    return tuple(markers)


def load_config(target: Path, config_path: Optional[Path]) -> Dict[str, Any]:
    candidates: List[Path] = []
    if config_path is not None:
        candidates.append(config_path)
    else:
        base = target if target.is_dir() else target.parent
        candidates.extend([base / ".antislop.json", base.parent / ".antislop.json"])

    for cand in candidates:
        if cand.is_file():
            with open(cand, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    return {}


def strip_swift_comments(lines: List[str]) -> List[Tuple[int, str]]:
    """Return (1-based line_num, code_without_comments) for Swift files."""
    out: List[Tuple[int, str]] = []
    in_block = False
    for idx, raw in enumerate(lines, 1):
        i = 0
        n = len(raw)
        buf = []
        in_str = False
        while i < n:
            if in_block:
                if raw[i : i + 2] == "*/":
                    in_block = False
                    i += 2
                else:
                    i += 1
                continue
            ch = raw[i]
            if not in_str:
                if raw[i : i + 2] == "//":
                    break
                if raw[i : i + 2] == "/*":
                    in_block = True
                    i += 2
                    continue
                if ch == '"':
                    in_str = True
                buf.append(ch)
            else:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(raw[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_str = False
            i += 1
        out.append((idx, "".join(buf)))
    return out


def strip_web_comments(lines: List[str]) -> List[Tuple[int, str]]:
    """Return (1-based line_num, code_without_comments) for web source files."""
    out: List[Tuple[int, str]] = []
    in_block = False
    in_html_comment = False
    for idx, raw in enumerate(lines, 1):
        s = raw
        if in_block:
            end = s.find("*/")
            if end == -1:
                continue
            s = s[end + 2 :]
            in_block = False
        if in_html_comment:
            end = s.find("-->")
            if end == -1:
                continue
            s = s[end + 3 :]
            in_html_comment = False
        s = re.sub(r"/\*.*?\*/", "", s)
        s = re.sub(r"<!--.*?-->", "", s)
        if "/*" in s:
            s = s[: s.index("/*")]
            in_block = True
        if "<!--" in s:
            s = s[: s.index("<!--")]
            in_html_comment = True
        s = re.sub(r"(?<!:)//.*$", "", s)
        out.append((idx, s))
    return out


def audit_swift_files(
    root: Path,
    *,
    profile: str = "balanced",
    ui_dirs: Tuple[str, ...],
    allowed_sizes: Optional[Set[str]],
    allowed_hex: Optional[Set[str]],
    brand_files: Set[str],
    brand_color_scopes: Dict[str, List[str]],
    chart_files: Set[str],
    chart_shapes: Set[str],
    max_size_count: int = DEFAULT_MAX_SIZE_COUNT,
    max_hex_count: int = DEFAULT_MAX_HEX_COUNT,
    scope: str = "ui",
) -> Tuple[Dict[str, List[str]], Dict[str, object]]:
    findings: Dict[str, List[str]] = collections.defaultdict(list)
    observed_sizes: collections.Counter[str] = collections.Counter()
    observed_hex: collections.Counter[str] = collections.Counter()
    observed_chromatic_hex: collections.Counter[str] = collections.Counter()
    size_occurrences: Dict[str, List[str]] = collections.defaultdict(list)
    hex_occurrences: Dict[str, List[str]] = collections.defaultdict(list)
    chromatic_hex_occurrences: Dict[str, List[str]] = collections.defaultdict(list)

    all_swift = sorted(
        p for p in root.rglob("*.swift")
        if not any(part in p.parts for part in (".build", "build", "DerivedData", ".git"))
    )

    ui_scope_fallback = False
    if scope == "ui":
        files = [
            p for p in all_swift
            if any(str(p.relative_to(root)).replace("\\", "/").startswith(d) for d in ui_dirs)
        ]
        if not files and all_swift:
            files = all_swift
            ui_scope_fallback = True
    else:
        files = all_swift

    ui_rel_set = {str(p.relative_to(root)).replace("\\", "/") for p in files}

    for font_ext in ("*.ttf", "*.otf", "*.woff", "*.woff2"):
        for fp in root.rglob(font_ext):
            fname = fp.name.lower()
            if "inter" in fname:
                findings["no_inter"].append(f"{fp}: bundled font asset")
            if "instrument" in fname:
                findings["no_instrument_serif"].append(f"{fp}: bundled font asset")
            if "geist" in fname:
                findings["no_geist"].append(f"{fp}: bundled font asset")
            if any(m in fname for m in ("mono", "menlo", "courier", "jetbrains", "firacode")):
                findings["no_monospace"].append(f"{fp}: bundled monospace font asset")

    re_inter = re.compile(
        r'(\.inter\(|InterVariable|interNSFont|interTracking|registerInter|\bFont\+Inter\b|"Inter")'
    )
    re_instrument = re.compile(r"Instrument\s*Serif|InstrumentSerif", re.I)
    re_geist = re.compile(r"\bGeist\b", re.I)
    re_monospace = re.compile(
        r"design:\s*\.monospaced\b|\.monospaced\s*\(|monospacedSystemFont|SFMono|Menlo|Courier"
    )
    re_em_dash = re.compile(r'"[^"\n]*\u2014[^"\n]*"')
    re_pills = re.compile(r"\bCapsule\s*\(")
    re_strict_borders = re.compile(r"\.strokeBorder\(|\.border\(|glassBorder|ctaGradientBorder")
    re_flashy_borders = re.compile(r"\.ctaGradientBorder\s*\(")
    re_stroke_generic = re.compile(r"\.stroke\(")
    re_animations = re.compile(
        r"\bwithAnimation\b|\.animation\s*\(|\.transition\s*\(|\.contentTransition\s*\(|\bTimelineView\s*\(|\.repeatForever\b"
    )
    re_canvas = re.compile(r"\bCanvas\s*\{")
    re_shape = re.compile(r"\bstruct\s+(\w+)\s*:\s*(?:Insettable)?Shape\b")
    re_weights = re.compile(
        r"(?:weight:\s*\.(ultraLight|thin|light|medium|semibold|heavy|black)|\.fontWeight\(\s*\.(ultraLight|thin|light|medium|semibold|heavy|black)\s*\))"
    )
    re_explicit_font_size = re.compile(
        r"(?:\.system\([^)]*size:\s*([0-9]+(?:\.[0-9]+)?)|\.custom\([^)]*size:\s*([0-9]+(?:\.[0-9]+)?)|\.inter\([^)]*size:\s*([0-9]+(?:\.[0-9]+)?)|systemFont\(ofSize:\s*([0-9]+(?:\.[0-9]+)?))"
    )
    re_sys_text_style = re.compile(
        r"\.font\(\s*(?:Font)?\.(largeTitle|title|title2|title3|headline|subheadline|body|callout|footnote|caption|caption2)\b"
    )
    re_hex = re.compile(r'(?:Color|NSColor)\(\s*hex:\s*"#?([0-9A-Fa-f]{3,8})"\s*\)')
    re_rgb = re.compile(r"(?:Color|NSColor)\(\s*(?:srgbRed|red)\s*:")
    re_named_color = re.compile(
        r"\bColor\.(blue|green|red|orange|yellow|purple|pink|cyan|indigo|mint|teal|brown)\b"
    )
    re_divider = re.compile(
        r"\bDivider\s*\(|SectionDivider|MetricDivider|rowDivider|\.frame\(\s*(?:height|width)\s*:\s*1(?:\.0)?\s*\)"
    )
    re_micro_text_prop = re.compile(
        r"(?:Text\([^)]+\)\.font\([^\n]*(?:size:\s*(?:[0-9]|10|11)(?:\.[0-9]+)?\b|\.caption2|\.footnote))"
    )
    re_filler_copy = re.compile(
        r'"[^"\n]*(?:Hover to inspect|Hover any |Click to inspect|Click the icon to customize|Tap to inspect)[^"\n]*"',
        re.I,
    )
    re_low_contrast_swift = re.compile(
        r"\.foreground(?:Style|Color)\(\s*(?:Color\.)?white\.opacity\(\s*(0?\.\d+)\s*\)"
    )

    stroke_chart_tokens = {"TimeSeries", "Sparkline"} | chart_shapes

    for path in files:
        rel = str(path.relative_to(root)).replace("\\", "/")
        is_preview_line = False
        is_brand_asset_file = matches_any_glob(rel, brand_files)
        is_chart_file = matches_any_glob(rel, chart_files)
        scoped_markers = matching_scope_markers(rel, brand_color_scopes)
        brand_scope_depth: Optional[int] = None

        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            raw_lines = f.readlines()

        cleaned = strip_swift_comments(raw_lines)
        for line_no, code in cleaned:
            s = code.strip()
            if not s:
                continue
            if s.startswith("#Preview"):
                is_preview_line = True
            if is_preview_line:
                continue

            if scoped_markers:
                if brand_scope_depth is None and any(m in s for m in scoped_markers):
                    brand_scope_depth = max(1, s.count("{") - s.count("}"))
                elif brand_scope_depth is not None:
                    brand_scope_depth += s.count("{") - s.count("}")

            allow_brand_colors = is_brand_asset_file or (brand_scope_depth is not None)
            if brand_scope_depth is not None and brand_scope_depth <= 0:
                brand_scope_depth = None

            loc = f"{rel}:{line_no}"

            if re_inter.search(s):
                findings["no_inter"].append(f"{loc}: {s[:110]}")
            if re_instrument.search(s):
                findings["no_instrument_serif"].append(f"{loc}: {s[:110]}")
            if re_geist.search(s):
                findings["no_geist"].append(f"{loc}: {s[:110]}")
            if re_monospace.search(s):
                findings["no_monospace"].append(f"{loc}: {s[:110]}")
            if re_em_dash.search(s) and '["- ",' not in s and '"• "' not in s:
                findings["no_em_dash"].append(f"{loc}: {s[:110]}")
            if re_pills.search(s):
                findings["no_pills"].append(f"{loc}: {s[:110]}")

            if profile == "strict-flat":
                if re_strict_borders.search(s):
                    findings["no_borders"].append(f"{loc}: {s[:110]}")
                if (
                    re_stroke_generic.search(s)
                    and not any(tok in s for tok in stroke_chart_tokens)
                    and not is_chart_file
                    and not (is_brand_asset_file and "ctx.stroke(" in s)
                ):
                    findings["no_borders"].append(f"{loc}: {s[:110]}")
                if re_divider.search(s):
                    findings["no_dividers"].append(f"{loc}: {s[:110]}")
            else:
                if re_flashy_borders.search(s):
                    findings["no_borders"].append(f"{loc}: {s[:110]}")

            if re_animations.search(s):
                findings["no_animations"].append(f"{loc}: {s[:110]}")

            allow_canvas = is_brand_asset_file or is_chart_file
            if profile == "strict-flat":
                if re_canvas.search(s) and not allow_canvas:
                    findings["no_complex_line_art"].append(f"{loc}: Canvas block")
                m_shape = re_shape.search(s)
                if m_shape and m_shape.group(1) not in chart_shapes and not allow_canvas:
                    findings["no_complex_line_art"].append(f"{loc}: Shape {m_shape.group(1)}")

            if re_weights.search(s):
                findings["only_regular_bold"].append(f"{loc}: {s[:110]}")

            m_style = re_sys_text_style.search(s)
            if m_style:
                findings["max_4_type_scales"].append(f"{loc}: semantic text style .{m_style.group(1)}")
                if m_style.group(1) in ("footnote", "caption2"):
                    findings["no_micro_text"].append(f"{loc}: micro semantic style .{m_style.group(1)}")

            for m in re_explicit_font_size.finditer(s):
                sz = next((g for g in m.groups() if g is not None), None)
                if sz is not None:
                    norm_sz = normalize_size(sz)
                    observed_sizes[norm_sz] += 1
                    size_occurrences[norm_sz].append(f"{loc}: font size {sz}")
                    if allowed_sizes is not None and norm_sz not in allowed_sizes:
                        findings["max_4_type_scales"].append(f"{loc}: non-canonical font size {sz}")
                    try:
                        if float(sz) < 12.0:
                            findings["no_micro_text"].append(f"{loc}: sub-12pt font size {sz}")
                    except ValueError:
                        pass

            if re_micro_text_prop.search(s):
                findings["no_micro_text"].append(f"{loc}: {s[:110]}")
            if re_filler_copy.search(s):
                findings["no_filler_copy"].append(f"{loc}: {s[:110]}")
            for m_op in re_low_contrast_swift.finditer(s):
                try:
                    if float(m_op.group(1)) < 0.45:
                        findings["no_low_contrast_text"].append(f"{loc}: low-contrast foreground opacity {m_op.group(1)}")
                except ValueError:
                    pass

            if not allow_brand_colors:
                for m in re_hex.finditer(s):
                    _record_hex_match(
                        normalize_hex(m.group(1)),
                        loc,
                        profile=profile,
                        allowed_hex=allowed_hex,
                        observed_hex=observed_hex,
                        observed_chromatic_hex=observed_chromatic_hex,
                        hex_occurrences=hex_occurrences,
                        chromatic_hex_occurrences=chromatic_hex_occurrences,
                        findings=findings,
                    )

                if re_rgb.search(s):
                    findings["max_2_colors_3_shades"].append(f"{loc}: raw RGB color")
                if re_named_color.search(s):
                    findings["max_2_colors_3_shades"].append(f"{loc}: named SwiftUI color {s[:90]}")

    if allowed_sizes is None and len(observed_sizes) > max_size_count:
        kept_sizes = {sz for sz, _ in observed_sizes.most_common(max_size_count)}
        for sz, locs in size_occurrences.items():
            if sz not in kept_sizes:
                findings["max_4_type_scales"].extend(locs)

    _apply_hex_budget(
        profile=profile,
        allowed_hex=allowed_hex,
        max_hex_count=max_hex_count,
        observed_hex=observed_hex,
        observed_chromatic_hex=observed_chromatic_hex,
        hex_occurrences=hex_occurrences,
        chromatic_hex_occurrences=chromatic_hex_occurrences,
        findings=findings,
    )

    if scope == "ui":
        for p in all_swift:
            rel = str(p.relative_to(root)).replace("\\", "/")
            if rel in ui_rel_set:
                continue
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                raw_lines = f.readlines()
            for line_no, code in strip_swift_comments(raw_lines):
                if re_em_dash.search(code):
                    findings["no_em_dash"].append(f"{rel}:{line_no}: {code.strip()[:110]}")

    meta = {
        "files_scanned": len(files),
        "profile": profile,
        "ui_scope_fallback": ui_scope_fallback,
        "observed_font_sizes": dict(observed_sizes.most_common()),
        "observed_hex_colors": dict(observed_hex.most_common()),
    }
    return findings, meta


def audit_web_files(
    root: Path,
    *,
    profile: str = "balanced",
    allowed_sizes: Optional[Set[str]],
    allowed_hex: Optional[Set[str]],
    brand_files: Set[str],
    chart_files: Optional[Set[str]] = None,
    max_size_count: int = DEFAULT_MAX_SIZE_COUNT,
    max_hex_count: int = DEFAULT_MAX_HEX_COUNT,
) -> Tuple[Dict[str, List[str]], Dict[str, object]]:
    chart_files = chart_files or set()
    findings: Dict[str, List[str]] = collections.defaultdict(list)
    observed_sizes: collections.Counter[str] = collections.Counter()
    observed_hex: collections.Counter[str] = collections.Counter()
    observed_chromatic_hex: collections.Counter[str] = collections.Counter()
    size_occurrences: Dict[str, List[str]] = collections.defaultdict(list)
    hex_occurrences: Dict[str, List[str]] = collections.defaultdict(list)
    chromatic_hex_occurrences: Dict[str, List[str]] = collections.defaultdict(list)

    exts = ("*.html", "*.css", "*.scss", "*.tsx", "*.jsx", "*.ts", "*.js")
    files_set: Set[Path] = set()
    skip_parts = {"node_modules", "dist", ".next", "build", ".git", ".turbo", "out"}
    for ext in exts:
        for p in root.rglob(ext):
            if any(part in p.parts for part in skip_parts):
                continue
            files_set.add(p)
    files = sorted(files_set)

    re_checks = {
        "no_inter": re.compile(r"\bInter\b|font-inter|InterVariable", re.I),
        "no_instrument_serif": re.compile(r"Instrument\s*Serif|instrument-serif", re.I),
        "no_geist": re.compile(r"\bGeist\b|geist-sans|geist-mono", re.I),
        "no_monospace": re.compile(
            r"ui-monospace|JetBrains\s*Mono|Fira\s*Code|SFMono|Menlo|Courier|font-mono|\bmonospace\b",
            re.I,
        ),
        "no_em_dash": re.compile(r"\u2014|&mdash;"),
        "no_pills": re.compile(r'rounded-full|border-radius:\s*999\d*px|class(?:Name)?="[^"]*\bpill\b'),
        "no_animations": re.compile(
            r"@keyframes|\banimation(?:-name)?\s*:|\btransition(?:-property)?\s*:|\bmotion\.|\banimate-(?:pulse|bounce|spin|ping)\b"
        ),
        "only_regular_bold": re.compile(
            r"font-weight:\s*(?:100|200|300|500|600|800|900|light|medium|semibold)\b"
            r"|\bfont-(?:thin|extralight|light|medium|semibold|extrabold|black)\b"
        ),
        "no_filler_copy": re.compile(
            r"\b(?:Hover to inspect|Hover any |Click to inspect|Click the icon to customize|Tap to inspect)\b",
            re.I,
        ),
    }

    re_low_contrast_css = re.compile(r"\bcolor\s*:\s*rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*(0?\.\d+)\s*\)", re.I)
    re_low_contrast_tw = re.compile(r"\btext-white/([0-9]{1,3})\b")

    re_strict_web_borders = re.compile(
        r"(?:^|[;\s{])border(?:-(?:top|right|bottom|left|inline|block|color|width|style))?\s*:\s*(?!none\b|0(?:px)?\b|transparent\b)"
        r"|\bborder(?:-(?:t|r|b|l|x|y))?-(?:white|black|slate|zinc|gray|neutral|stone|red|emerald|green|blue|\d+|\[)"
        r"|(?<![-\w])border(?=\s|[\"'])"
    )
    re_strict_web_dividers = re.compile(
        r'<hr\b|\bdivider\b|border-(?:b|t)(?:-(?!0\b)\w+|(?=\s|["\']))'
    )
    re_flashy_web_borders = re.compile(r"border-image\s*:\s*linear-gradient|ring-purple|ring-indigo|shadow-glow")

    re_css_font_size = re.compile(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?(?:px|rem|em))", re.I)
    re_tw_text_size = re.compile(r"\btext-(xs|sm|base|lg|xl|[2-9]xl|\[[0-9]+(?:\.[0-9]+)?(?:px|rem)\])\b")
    re_web_hex = re.compile(r"(?<![/\w=&(])#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b")
    re_svg_open = re.compile(r"<svg\b", re.I)
    re_svg_close = re.compile(r"</svg\s*>", re.I)
    re_svg_primitive = re.compile(r"<(?:path|polyline|polygon|circle|ellipse|rect|line)\b", re.I)

    for p in files:
        rel = str(p.relative_to(root)).replace("\\", "/")
        is_brand_file = matches_any_glob(rel, brand_files)
        is_chart_file = matches_any_glob(rel, chart_files)
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        in_svg = False
        svg_start_line = 0
        svg_primitives = 0

        for line_no, code in strip_web_comments(lines):
            s = code.strip()
            if not s:
                continue
            loc = f"{rel}:{line_no}"

            for key, pat in re_checks.items():
                if pat.search(s):
                    findings[key].append(f"{loc}: {s[:110]}")

            if profile == "strict-flat":
                if re_strict_web_borders.search(s):
                    findings["no_borders"].append(f"{loc}: {s[:110]}")
                if re_strict_web_dividers.search(s):
                    findings["no_dividers"].append(f"{loc}: {s[:110]}")
            else:
                if re_flashy_web_borders.search(s):
                    findings["no_borders"].append(f"{loc}: {s[:110]}")

            for m in re_css_font_size.finditer(s):
                raw_sz = m.group(1)
                norm_sz = normalize_size(raw_sz)
                observed_sizes[norm_sz] += 1
                size_occurrences[norm_sz].append(f"{loc}: font-size {raw_sz}")
                if allowed_sizes is not None:
                    num_only = norm_sz[:-2] if norm_sz.endswith("px") else norm_sz
                    if norm_sz not in allowed_sizes and num_only not in allowed_sizes:
                        findings["max_4_type_scales"].append(f"{loc}: non-canonical font-size {raw_sz}")
                if raw_sz.lower().endswith("px"):
                    try:
                        if float(raw_sz[:-2]) < 12.0:
                            findings["no_micro_text"].append(f"{loc}: sub-12px font-size {raw_sz}")
                    except ValueError:
                        pass

            for m in re_tw_text_size.finditer(s):
                tok = m.group(1)
                if tok.startswith("[") and tok.endswith("]"):
                    inner = tok[1:-1]
                    norm_sz = normalize_size(inner)
                    if inner.lower().endswith("px"):
                        try:
                            if float(inner[:-2]) < 12.0:
                                findings["no_micro_text"].append(f"{loc}: sub-12px text-[{inner}]")
                        except ValueError:
                            pass
                else:
                    norm_sz = f"text-{tok}"
                observed_sizes[norm_sz] += 1
                size_occurrences[norm_sz].append(f"{loc}: text-{tok}")
                if allowed_sizes is not None:
                    num_only = norm_sz[:-2] if norm_sz.endswith("px") else norm_sz
                    if norm_sz not in allowed_sizes and num_only not in allowed_sizes:
                        findings["max_4_type_scales"].append(f"{loc}: non-canonical size text-{tok}")

            for m_op in re_low_contrast_css.finditer(s):
                try:
                    if float(m_op.group(1)) < 0.45:
                        findings["no_low_contrast_text"].append(f"{loc}: low-contrast rgba alpha {m_op.group(1)}")
                except ValueError:
                    pass
            for m_tw in re_low_contrast_tw.finditer(s):
                try:
                    if int(m_tw.group(1)) < 45:
                        findings["no_low_contrast_text"].append(f"{loc}: low-contrast text-white/{m_tw.group(1)}")
                except ValueError:
                    pass

            if not is_brand_file:
                for m in re_web_hex.finditer(s):
                    _record_hex_match(
                        normalize_hex(m.group(1)),
                        loc,
                        profile=profile,
                        allowed_hex=allowed_hex,
                        observed_hex=observed_hex,
                        observed_chromatic_hex=observed_chromatic_hex,
                        hex_occurrences=hex_occurrences,
                        chromatic_hex_occurrences=chromatic_hex_occurrences,
                        findings=findings,
                    )

            if not is_brand_file and not is_chart_file:
                if re_svg_open.search(s):
                    in_svg = True
                    svg_start_line = line_no
                    svg_primitives = 0
                if in_svg:
                    svg_primitives += len(re_svg_primitive.findall(s))
                    if re_svg_close.search(s):
                        threshold = 4 if profile == "strict-flat" else 6
                        if svg_primitives > threshold:
                            findings["no_complex_line_art"].append(
                                f"{rel}:{svg_start_line}: inline <svg> with {svg_primitives} vector primitives"
                            )
                        in_svg = False

    if allowed_sizes is None and len(observed_sizes) > max_size_count:
        kept_sizes = {sz for sz, _ in observed_sizes.most_common(max_size_count)}
        for sz, locs in size_occurrences.items():
            if sz not in kept_sizes:
                findings["max_4_type_scales"].extend(locs)

    _apply_hex_budget(
        profile=profile,
        allowed_hex=allowed_hex,
        max_hex_count=max_hex_count,
        observed_hex=observed_hex,
        observed_chromatic_hex=observed_chromatic_hex,
        hex_occurrences=hex_occurrences,
        chromatic_hex_occurrences=chromatic_hex_occurrences,
        findings=findings,
    )

    return findings, {
        "files_scanned": len(files),
        "profile": profile,
        "observed_font_sizes": dict(observed_sizes.most_common()),
        "observed_hex_colors": dict(observed_hex.most_common()),
    }


def _parse_csv(raw: Optional[str]) -> Optional[List[str]]:
    if raw is None:
        return None
    return [part.strip() for part in raw.split(",") if part.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit UI sources against anti-slop discipline.")
    parser.add_argument("target", type=Path, help="Path to Swift UI root or web project root")
    parser.add_argument("--config", type=Path, default=None, help="Path to .antislop.json config")
    parser.add_argument("--profile", choices=["balanced", "strict-flat"], default=None)
    parser.add_argument("--mode", choices=["auto", "swift", "web"], default=None)
    parser.add_argument("--scope", choices=["ui", "all"], default=None)
    parser.add_argument("--ui-dirs", default=None, help="Comma-separated Swift UI folder prefixes")
    parser.add_argument("--allowed-sizes", default=None, help="Comma-separated canonical font sizes")
    parser.add_argument("--allowed-hex", default=None, help="Comma-separated allowed hex colors (6-char)")
    parser.add_argument("--brand-files", default=None, help="Comma-separated globs for brand logo/palette modules")
    parser.add_argument("--chart-files", default=None, help="Comma-separated globs for quantitative chart/canvas modules")
    parser.add_argument("--chart-shapes", default=None, help="Comma-separated allowed SwiftUI chart Shape names")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any violations exist")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--show-samples", type=int, default=5, help="Max sample lines per rule")
    args = parser.parse_args()

    target = args.target.resolve()
    config = load_config(target, args.config)

    profile = args.profile or config.get("profile") or "balanced"
    mode = args.mode or config.get("mode") or "auto"
    if mode == "auto":
        has_swift = any(target.rglob("*.swift"))
        mode = "swift" if has_swift else "web"

    scope = args.scope or config.get("scope") or "ui"

    cfg_ui_dirs = config.get("ui_dirs")
    cli_ui_dirs = _parse_csv(args.ui_dirs)
    if cli_ui_dirs is not None:
        ui_dirs = tuple(d if d.endswith("/") else f"{d}/" for d in cli_ui_dirs)
    elif isinstance(cfg_ui_dirs, list) and cfg_ui_dirs:
        ui_dirs = tuple(str(d) if str(d).endswith("/") else f"{d}/" for d in cfg_ui_dirs)
    else:
        ui_dirs = DEFAULT_SWIFT_UI_DIRS

    cli_sizes = _parse_csv(args.allowed_sizes)
    cfg_sizes = config.get("allowed_sizes")
    if cli_sizes is not None:
        allowed_sizes: Optional[Set[str]] = {normalize_size(s) for s in cli_sizes}
    elif isinstance(cfg_sizes, list):
        allowed_sizes = {normalize_size(str(s)) for s in cfg_sizes} if cfg_sizes else None
    else:
        allowed_sizes = DEFAULT_ALLOWED_SWIFT_SIZES if mode == "swift" else None

    cli_hex = _parse_csv(args.allowed_hex)
    cfg_hex = config.get("allowed_hex")
    if cli_hex is not None:
        allowed_hex: Optional[Set[str]] = {normalize_hex(h) for h in cli_hex}
    elif isinstance(cfg_hex, list) and cfg_hex:
        allowed_hex = {normalize_hex(str(h)) for h in cfg_hex}
    else:
        allowed_hex = None

    cli_brand = _parse_csv(args.brand_files)
    cfg_brand = config.get("brand_files")
    if cli_brand is not None:
        brand_files: Set[str] = set(cli_brand)
    elif isinstance(cfg_brand, list):
        brand_files = {str(x) for x in cfg_brand}
    else:
        brand_files = set()

    cli_charts = _parse_csv(args.chart_files)
    cfg_charts = config.get("chart_files")
    if cli_charts is not None:
        chart_files: Set[str] = set(cli_charts)
    elif isinstance(cfg_charts, list):
        chart_files = {str(x) for x in cfg_charts}
    else:
        chart_files = set()

    raw_scopes = config.get("brand_color_scopes", {})
    brand_color_scopes: Dict[str, List[str]] = {}
    if isinstance(raw_scopes, dict):
        for pat, markers in raw_scopes.items():
            if isinstance(markers, list):
                brand_color_scopes[str(pat)] = [str(m) for m in markers]

    cli_shapes = _parse_csv(args.chart_shapes)
    cfg_shapes = config.get("chart_shapes")
    if cli_shapes is not None:
        chart_shapes = DEFAULT_CHART_SHAPES | set(cli_shapes)
    elif isinstance(cfg_shapes, list):
        chart_shapes = DEFAULT_CHART_SHAPES | {str(s) for s in cfg_shapes}
    else:
        chart_shapes = set(DEFAULT_CHART_SHAPES)

    max_size_count = int(config.get("max_size_count", DEFAULT_MAX_SIZE_COUNT))
    max_hex_count = int(config.get("max_hex_count", DEFAULT_MAX_HEX_COUNT))

    if mode == "swift":
        findings, meta = audit_swift_files(
            target,
            profile=profile,
            ui_dirs=ui_dirs,
            allowed_sizes=allowed_sizes,
            allowed_hex=allowed_hex,
            brand_files=brand_files,
            brand_color_scopes=brand_color_scopes,
            chart_files=chart_files,
            chart_shapes=chart_shapes,
            max_size_count=max_size_count,
            max_hex_count=max_hex_count,
            scope=scope,
        )
    else:
        findings, meta = audit_web_files(
            target,
            profile=profile,
            allowed_sizes=allowed_sizes,
            allowed_hex=allowed_hex,
            brand_files=brand_files,
            chart_files=chart_files,
            max_size_count=max_size_count,
            max_hex_count=max_hex_count,
        )

    counts = {r: len(findings.get(r, [])) for r in RULES_ORDER}
    total = sum(counts.values())

    if args.json:
        payload = {
            "target": str(target),
            "mode": mode,
            "profile": profile,
            "total_violations": total,
            "counts": counts,
            "meta": meta,
            "samples": {
                r: findings.get(r, [])[: args.show_samples]
                for r in RULES_ORDER
                if findings.get(r)
            },
        }
        print(json.dumps(payload, indent=2))
    else:
        print(f"Anti-Slop Audit: {target} (mode={mode}, profile={profile}, files={meta.get('files_scanned')})")
        print(f"Total violations: {total}")
        for r in RULES_ORDER:
            c = counts[r]
            mark = "PASS" if c == 0 else "FAIL"
            print(f"  [{mark}] {r:24s}: {c}")
            if c > 0 and args.show_samples > 0:
                for sample in findings[r][: args.show_samples]:
                    print(f"      - {sample}")
        if meta.get("observed_font_sizes"):
            print(f"Observed font sizes ({len(meta['observed_font_sizes'])}): {meta['observed_font_sizes']}")
        if meta.get("observed_hex_colors"):
            print(f"Observed hex colors ({len(meta['observed_hex_colors'])}): {meta['observed_hex_colors']}")

    return 1 if (args.strict and total > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
