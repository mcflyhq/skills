---
name: ai-anti-slop
description: >-
  Enforces strict anti-slop visual, typographic, color, motion, and copy
  discipline across all UI projects (SwiftUI, AppKit, HTML/CSS, React/Next.js)
  while preserving authentic domain brand logos, data-viz semantics, and
  intentional layout contrast. Use when designing, reviewing, refactoring, or
  auditing any user interface to remove AI-slop fonts, pills, borders,
  animations, complex decorative line art, micro captions, extra
  weights/scales/colors, em-dashes, and dividers.
---

# AI Anti-Slop UI Standard

Strict visual discipline for interfaces across all projects. Hierarchy comes from type scale, Regular vs Bold contrast, disciplined negative space, and clear tonal contrast, never decorative chrome. Deslopping removes generic AI scaffolding; it must never strip domain identity, data legibility, or visual craft.

## Non-Negotiable UI Chrome Rules

Do NOT put these in UI chrome:
1. **No Inter**: No Inter, InterVariable, or custom Inter font loaders. Use native system UI sans (`SF Pro` on Apple platforms, `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` on web).
2. **No Instrument Serif**: No Instrument Serif or decorative editorial serifs.
3. **No Geist**: No Geist Sans or Geist Mono.
4. **No Monospace**: No `design: .monospaced`, `.monospaced()`, `NSFont.monospacedSystemFont`, `JetBrains Mono`, `Fira Code`, `SFMono`, `Menlo`, `Courier`, or `font-mono`. (Proportional tabular numerals `.monospacedDigit()` / `font-variant-numeric: tabular-nums` on the system sans font are allowed for numeric alignment.)
5. **No em-dashes (`U+2014`)**: Replace em-dashes in UI copy with periods, commas, colons, middle dots, or parentheses, and use `"-"` for empty cells.
6. **No pills**: Zero `Capsule()`, rounded pill tags, `rounded-full` badges, or capsule filter chips around UI labels. Use flat inline text, a small status dot plus label, or clean low-radius rectangular controls (`2-8px`).
7. **No borders all over the place**: Zero `strokeBorder`, `.border()`, `1px solid` card outlines, gradient hairlines, or decorative button strokes. Separate groups via tonal fill steps (`canvas` vs `surface`) and negative space. (Data-series strokes and official third-party vector logo paths inside brand asset modules remain allowed.)
8. **No animations**: Zero `withAnimation`, `.animation(...)`, `.transition(...)`, `.contentTransition(...)`, `TimelineView` loops, CSS `@keyframes`, `animation:`, or `transition:`. State changes are instant and crisp.
9. **No complex decorative line art**: Zero wireframe hero illustrations, decorative radar/comb grids, animated mosaics, or custom ornamental SVG/Path artwork. Use system icons (`SF Symbols` / standard icons) or solid geometric shapes.
10. **No micro text below UI components**: Strip explanatory helper sentences, promotional subtitles, and redundant captions underneath headings, cards, inputs, modals, and buttons. Keep only real domain data (values, timestamps, symbols, counts, error states).
11. **No weights beyond Regular and Bold**: Strictly 2 font weights (`regular` / `400` and `bold` / `700`). Never use ultraLight, thin, light, medium, semibold, heavy, or black.
12. **No more than 4 type scales**: Define 4 canonical UI sizes (e.g., Display `32`, Title `20`, Body `14`, Meta `12`), keeping text and primary controls on one of those 4 steps with a `12pt` / `12px` readable floor for UI copy.
13. **No more than 2 chromatic colors and 3 neutral shades**: Strictly 3 neutral shades (`canvas`, `surface`, `ink` with opacity steps for secondary/muted text) plus at most 2 chromatic colors (`accent` for positive/active state, `danger` for negative/alert state) for UI chrome. Zero rainbow category tags or decorative gradients.
14. **No dividers**: Zero `Divider()`, `<hr>`, or `1px` vertical/horizontal separator lines. Use spacing (`12-32pt`), alignment, and tonal blocks instead.

## Protected Craft & Domain Boundaries (Never Nuke)

Anti-slop targets generic UI scaffolding, not what makes software recognizable, legible, or beautiful:

1. **Preserve authentic domain brand assets**: Never strip, greyscale, or replace third-party token, coin, chain, network, exchange, protocol, or app logos (vector artwork, bundled PNG/SVG images, or brand-specific entity highlight tints) with uniform grey boxes or generic monograms. Keep brand palettes and vector drawing isolated inside dedicated brand-asset modules/catalogs (`BrandIcons`, `AssetLogos`, entity brand specs) while still forbidding UI borders, capsule pills, and animations around those marks.
2. **Preserve unmistakable data-visualization encoding**: Quantitative charts (`TimeSeries`, sparklines, histograms) and timelines may combine the 3-shade + 2-color palette with crisp, borderless visual patterns (solid fill, 45-degree diagonal stripes, vertical stripes) and small `2px` inter-segment gaps so distinct domain states remain distinguishable at a glance.
3. **Always replace stripped chrome intentionally**:
   - Removing a card border means checking that the card fill (`surface`) reads cleanly against `canvas`, with disciplined padding and rhythm.
   - Removing a border from an unfilled progress or allocation track means using a translucent ink track (`ink` at `0.12-0.16` opacity), never reusing the surrounding `surface` color (which turns invisible on cards).
   - Removing container outlines from dense scrollable lists or canvases means adding explicit `.clipped()` (or `overflow: hidden`) and aligning viewport heights to integer multiples of row height (`floor(maxHeight / rowHeight) * rowHeight`) so partially sliced rows never bleed out the bottom fold.
   - Removing trailing borders from inline chart annotations means clamping widths and flipping short right-edge labels to the leading side of their bar when right margin is tight.
4. **Prevent dark-mode color inversion and blended ink bugs**:
   - In AppKit (`NSTextView` / `NSLayoutManager`), switching from semantic `NSColor.labelColor` to fixed light ink requires `textView.usesAdaptiveColorMappingForDarkAppearance = false`, otherwise Dark Appearance inverts light ink to near-black illegible grey.
   - Convert bridged `NSColor` instances via `.usingColorSpace(.sRGB)` before calling `.blended(withFraction:of:)` so highlighted entity spans never drop luminance.
5. **Distinguish decorative motion from functional affordance**: Strip gratuitous springs, bounce transitions, and continuous loops, but keep instant hover highlighting, pointing-hand cursors, live focus states, text carets, and native scroll physics intact.
6. **Allow proportional glyphs on tiny icon tiles**: Fallback circular/square asset tiles at `14-24pt` may size their short ticker glyph proportionally to diameter (`size * 0.34`, bold) so 2-3 letter symbols do not wrap or truncate.

## Replacement Grammar

| Slop pattern | Intentional replacement |
| :--- | :--- |
| Inter / Geist / Instrument Serif / Monospace | Native system sans (`Font.system(size:weight:)` + `.monospacedDigit()` on numbers) |
| Light / Medium / Semibold / >4 UI sizes | 4 canonical UI scales (`12, 14, 20, 32`) with `regular` or `bold` only |
| Rainbow UI pills / gradient card chrome | 3 shades (`canvas`, `surface`, `ink`) + 2 chromatic colors (`accent`, `danger`) |
| Bordered unfilled tracks | Translucent `ink` track (`0.14` opacity) + crisp `2-2.5pt` corner radius fill |
| Identical low-opacity timeline bars | Distinct borderless solid, diagonal-stripe, and vertical-stripe fills |
| Bordered cards & `Divider()` lines | Tonal `surface` blocks on `canvas` + `12-32pt` spacing + clipped scroll bounds |
| Micro helper copy under headings/inputs | Delete fluff sentences; keep real values, timestamps, symbols, and states |
| Generic grey boxes over token/chain logos | Authentic vector/bundled domain logos inside isolated brand modules |

## Safe Execution Workflow (Do Not Nuke the App)

1. **Partition the codebase before editing**: Tag files as **(a) UI Chrome**, **(b) Data Visualization**, or **(c) Brand Asset Modules/Catalogs**. Never run blind repo-wide hex-replacing or `Canvas`/`svg`-deleting codemods across `(b)` or `(c)`.
2. **Configure exceptions cleanly & run the strict auditor**:
   ```bash
   python3 scripts/audit_anti_slop.py <path-to-ui-root> --strict
   ```
   Optionally add `.antislop.json` in your UI root so project-specific palettes, brand logo files, and quantitative chart `Shape`s stay isolated without relaxing UI chrome rules:
   ```json
   {
     "allowed_hex": ["09090B", "161619", "F2F2F4", "4EBE96", "F05D72"],
     "brand_files": ["**/BrandIcons.swift", "**/LogoCatalog.tsx"],
     "brand_color_scopes": {
       "**/ChainGrid.swift": ["struct ChainGridIcon"]
     },
     "chart_shapes": ["DiagonalStripeShape", "VerticalStripeShape"]
   }
   ```
3. **Capture and inspect live renders**: Treat real rendered screenshots (light/dark appearance, dense timelines with scroll folds and edge labels, active rich-text composers, onboarding, settings) as the outside judge before finishing. Fix contrast inversions, half-sliced rows, invisible tracks, or missing domain logos immediately after visual review.
