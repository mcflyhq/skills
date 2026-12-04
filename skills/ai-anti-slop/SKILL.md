---
name: ai-anti-slop
description: >-
  Removes generic AI visual slop (Inter, monospace UI text, em-dashes, capsule
  pill soup, flashy borders, gratuitous animations, font/color bloat, filler
  micro-copy) across SwiftUI, AppKit, HTML/CSS, and React/Next.js while
  preserving obsidian glassmorphism, structural multi-column dividers, quiet
  1px card/input frames, data visualization, brand logos, and helpful UX copy.
---

# AI Anti-Slop UI Standard (Balanced)

High-craft software looks calm because typography, hierarchy, surface contrast, and data legibility carry the interface instead of noisy decoration. Anti-slop strips cliché AI scaffolding; it must never flatten away the structural chrome, glass layers, brand marks, or explanatory clarity that make an app usable and distinct.

## Two Profiles: Balanced (Default) vs Strict-Flat

* **`balanced` (default)**: Keeps translucent sidebar/drawer glassmorphism, `1px` architectural hairlines separating multi-column layouts, quiet `1px` frames on cards/inputs/key buttons, precision data-visualization charts/rug plots, authentic brand logos, and genuinely useful 1-line UX explanations. Strips every high-signal AI slop habit below.
* **`strict-flat` (optional `--profile strict-flat`)**: Brutalist zero-border, zero-divider mode for stark minimal editorial or terminal-like surfaces.

## Part 1: What Is AI Slop (Strip Strictly)

1. **No Inter, Instrument Serif, or Geist**: Remove `InterVariable`, custom serif display fonts, and Geist loaders. Use native OS system sans (`SF Pro` on Apple platforms, `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` on web).
2. **No Monospace on UI Chrome**: Zero `.monospaced()`, `design: .monospaced`, `NSFont.monospacedSystemFont`, `JetBrains Mono`, `SFMono`, `Menlo`, or `font-mono` on labels, badges, inputs, or buttons. Use proportional system sans with `.monospacedDigit()` (`font-variant-numeric: tabular-nums`) for aligned numbers.
3. **No Em-Dashes (`U+2014`) in UI Strings**: Replace prose em-dashes with colons, commas, periods, or middle dots, and use `"-"` for empty table cells.
4. **No Capsule Pill Soup**: Eliminate `Capsule()`, `rounded-full` status chips, gradient-washed floating tags, and pill-inside-pill segmented toggles. Use crisp low-radius controls (`6-8px`) or flat inline `dot + text`.
5. **No Neon, Gradient, or Stacked Card Borders**: Never put glowing gradients (`ctaGradientBorder`) or secondary bordered pill boxes inside an already-framed card. Keep borders flat `1px` neutral hairlines (`~6-14%` white/ink opacity).
6. **No Decorative Motion Loops**: Strip spring transitions on every hover, bouncing numeric counter transitions, shimmer keyframes, and ambient `TimelineView` loops. Keep instant crisp hover highlights, focus states, carets, and native OS scroll physics.
7. **Strictly 2 Font Weights (`Regular` and `Bold`)**: Never use ultraLight, thin, light, medium, semibold, heavy, or black weights. Contrast comes cleanly from Regular vs Bold and size steps.
8. **Maximum 4 Type Scales (`>= 12pt` / `12px` UI Floor)**: Snap all UI text onto 4 canonical scales (e.g., `12, 14, 20, 32`). Never scatter `10.5pt`, `11.5pt`, `13.5pt`, `15pt`, `17pt`, `24pt`, `28pt` micro-variations across screens.
9. **Maximum 2 Chromatic UI Colors + 3 Neutral Shades**: Lock UI chrome to 3 neutral background/ink levels (plus opacity steps for secondary text and `1px` hairlines) and 2 chromatic semantic colors (`accent` for positive/active state, `danger` for negative/alert state). Unify stray purple, blue, orange, or yellow chrome tokens into those 2 chromatic colors + neutral ink.
10. **No Filler Micro-Copy or Wireframe Clipart**: Strip generic "Hover to inspect" fluff or decorative multi-path hero wireframe illustrations unrelated to real data or logos.

## Part 2: Architectural Craft to Preserve (Never Nuke)

1. **Preserve Glassmorphism & Elevation Tiers**: Frosted/obsidian translucent sidebars, elevated rows, and subtle backdrop contrast remain intact where they anchor navigation hierarchy.
2. **Preserve Multi-Column Structural Hairlines**: Keep clean `1px` vertical column separators (navigation rail | main stage | right inspector), header dividers, and subtle `0.04-0.08` row hairlines in dense financial tables.
3. **Preserve Restrained `1px` Frames on Interactive Targets**: Cards, modal panels, search inputs, inline unit-cost fields, and secondary buttons keep a subtle `1px` border when dark-on-dark fill contrast (`#000` vs `#0C0C0C`) needs crisp spatial edges.
4. **Preserve Quantitative Data Visualization**: Keep distribution rug plots, histograms, time-series curves, and framed multi-pattern bars (`solid`, `45deg diagonal hatch`, `vertical hatch` using the 2 chromatic colors + neutral ink) so dense states remain scannable.
5. **Preserve Authentic Domain Logos**: Never erase or monochrome third-party token, chain, protocol, or exchange marks (`BrandIcons`, `LogoCatalog`, vector SVG/Canvas glyphs, built-in entity highlight hexes). Isolate them in configured brand modules/helpers.
6. **Preserve Useful Functional UX Copy**: Keep real onboarding mode explanations, provider capability taglines, security/Keychain disclosures, and keyboard shortcut bars that actually teach users how the tool works.
7. **Fix Contrast, Clipping, and Label Fit**:
   - In AppKit (`NSTextView`), set `usesAdaptiveColorMappingForDarkAppearance = false` when using explicit light ink colors so Dark Appearance never inverts text to near-black grey.
   - Convert bridged `NSColor` instances with `.usingColorSpace(.sRGB)` before `.blended(...)`.
   - Use `.clipped()` and snap scrollable timeline heights to integer multiples of row height (`floor(maxHeight / rowHeight) * rowHeight`) so bottom rows never slice in half.
   - When right-edge timeline/chart labels run out of trailing space, flip them cleanly to the leading edge of their bar (`anchor: .trailing`) instead of clipping or hiding them.

## Part 3: Flagship Precision Craft (V3)

1. **Milled Specular Rims & Concentric Radii**: Upgrade flat `1px` surface strokes on hero cards and elevated panels to subtle top-lit obsidian specular rims (`top 0.14` to `bottom 0.04` white gradient over `#0C0C0C`) and lock all UI geometry onto a single 4-step concentric radius scale (`micro 6px`, `control 8px`, `card 12px`, `sheet 14px` so outer radius = inner radius + padding).
2. **Dark-Mode WCAG AA Ink Floor (`>= 0.45` Opacity)**: Never set readable secondary/placeholder/caption foreground text below `0.45` white opacity on `#0C0C0C` or `#151515` dark obsidian surfaces (`4.5:1` minimum contrast), and never place dark charcoal glyphs inside dark brand icon badges.
3. **Reserve Danger Red Strictly for Danger**: Restrict red ink (`lossRed`) strictly to financial losses, unresolved data gaps, destructive actions, and failed/unavailable services. Never paint rewards, staking/vesting accruals, caution thresholds, or unconfigured optional keys in red; use `accent` for earned yield and subtle neutral/caution tones for pending optional setup.
4. **3-Tier Header Ceiling & Flat Single-Surface Container Rhythm**: Keep workspace headers within 3 clean horizontal tiers (title + view toggle, optional scoped telemetry strip, filter bar). Render high-density ledgers as hairline-divided rows inside one milled group container per section instead of stacking borders inside borders, and flatten sheets onto one obsidian surface.
5. **Financial Data Honesty & Micro-Typography Hygiene**: Format currency consistently across views (e.g., pinned `en_US` with exact cents so `Proceeds - Cost basis = Realized PnL` reconciles visually), zero-pad timestamps (`.minute(.twoDigits)`), remove hard `15px` height clamps on `12px` badges, match singular/plural counts (`1 lot` vs `2 lots`), and place hover row actions inline without occluding trailing financial figures.

## Auditor Usage

Run the configurable zero-dependency Python auditor across all 16 checks (14 structural + `no_filler_copy` + `no_low_contrast_text`) in balanced mode (default) or brutalist flat mode:

```bash
python3 scripts/audit_anti_slop.py <path-to-ui-root> --profile balanced --strict
```

Optional `.antislop.json` in your UI root declares palette tokens, isolated brand-asset modules, chart `Canvas`/data-viz files, and quantitative `Shape` primitives:

```json
{
  "profile": "balanced",
  "allowed_hex": ["000000", "0C0C0C", "F2F2F4", "4EBE96", "F05D72"],
  "brand_files": ["**/BrandIcons.swift", "**/LogoCatalog.tsx"],
  "brand_color_scopes": {
    "**/ChainGrid.swift": ["struct ChainGridIcon"]
  },
  "chart_files": ["**/TimelineCanvasView.swift"],
  "chart_shapes": ["TimeSeriesShape", "SparklineShape"]
}
```

In `balanced` mode (the default), monochrome gray and obsidian surface steps (`<= 36` per RGB channel) are treated as neutral shade variations while chromatic colors are enforced against the 2-color cap.

Always inspect live rendered Before/After screenshots across primary screens (navigation + inspector columns, data timelines, onboarding, settings, and active text inputs) after running the auditor.
