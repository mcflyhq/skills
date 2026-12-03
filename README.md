# Skills

[![skills.sh](https://skills.sh/b/mcflyhq/skills)](https://skills.sh/mcflyhq/skills)

Reusable agent skills forged while shipping native macOS and web interfaces.

## Install

```bash
npx skills@latest add mcflyhq/skills --skill ai-anti-slop
```

## Included Skills

* **[ai-anti-slop](./skills/ai-anti-slop/SKILL.md)**: Enforces strict anti-slop discipline across UI chrome (SwiftUI, AppKit, HTML/CSS, React/Next.js) while explicitly protecting authentic domain brand logos, data-visualization semantics, and layout legibility. Includes a configurable zero-dependency Python auditor ([`audit_anti_slop.py`](./skills/ai-anti-slop/scripts/audit_anti_slop.py)).

## Why `ai-anti-slop`

Naive "remove borders, extra colors, and custom drawing" prompts tend to wreck real software:
* Removing `.strokeBorder` or outer outlines wipes out brand rings inside third-party logos.
* Stripping non-palette hex codes replaces recognizable token, chain, and protocol marks with grey monograms.
* Swapping semantic dark-mode text colors (`NSColor.labelColor`) for fixed light ink without setting `usesAdaptiveColorMappingForDarkAppearance = false` inverts typed text into illegible dark grey.
* Deleting borders around unfilled progress tracks or unclipped scroll viewports leaves invisible tracks and half-sliced overflow rows.

`ai-anti-slop` separates **UI Chrome** (strictly `4` type scales, Regular/Bold only, `3` neutral shades + `2` chromatic colors, zero pills, borders, dividers, animations, Inter/Geist/Instrument Serif/monospace, micro fluff copy, or em-dashes) from **Data Visualization** and **Brand Asset Modules** so you strip generic chrome without breaking visual craft.

## Running the Auditor

Scan a SwiftUI/AppKit or Web UI tree directly:

```bash
python3 skills/ai-anti-slop/scripts/audit_anti_slop.py path/to/ui --strict
```

Use an optional `.antislop.json` in your UI root (or `--config`) to declare project palette tokens, isolated brand-asset modules, scoped helpers, and quantitative chart `Shape` primitives:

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

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
