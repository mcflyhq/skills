# Skills

[![skills.sh](https://skills.sh/b/mcflyhq/skills)](https://skills.sh/mcflyhq/skills)

Reusable agent skills forged while shipping native macOS and web interfaces.

## Install

```bash
npx skills@latest add mcflyhq/skills --skill ai-anti-slop
```

## Included Skills

* **[ai-anti-slop](./skills/ai-anti-slop/SKILL.md)**: Enforces calm typographic, palette, pill, and motion discipline across UI chrome (SwiftUI, AppKit, HTML/CSS, React/Next.js) while preserving architectural glassmorphism, structural column dividers, quiet `1px` card/input frames, precision data-visualization charts, authentic domain brand logos, and helpful UX copy. Includes a configurable zero-dependency Python auditor ([`audit_anti_slop.py`](./skills/ai-anti-slop/scripts/audit_anti_slop.py)).

## Why `ai-anti-slop`

Brutalist "delete every border, divider, shadow, subtitle, and custom canvas" prompts tend to hollow out real software:
* Removing glass elevation and `1px` structural hairlines flattens 3-column workspace layouts and turns dark-on-dark controls mushy.
* Stripping `.strokeBorder` or brand hex codes erases inner logo rings and reduces recognizable token, chain, and protocol marks to grey squares.
* Deleting short explanatory copy under onboarding choices and settings cards leaves users guessing what controls actually do.

`ai-anti-slop` ships with a **`balanced` profile (default)** and an optional **`strict-flat` profile** across **16 automated checks**:
* **Always strips real slop**: Inter, Instrument Serif, Geist, monospace UI fonts, em-dashes (`U+2014`), `Capsule()`/rainbow pill soup, neon gradient borders, gratuitous animations, >2 font weights (`Regular` / `Bold`), >4 type scales / `<12pt` captions, rainbow UI chrome (>2 chromatic colors + 3 neutral shades), filler meta-copy ("Hover to inspect"), and sub-`0.45` dark-mode low-contrast ink.
* **Enforces V3 precision craft**: Milled specular `1px` top-lit rims, 4-step concentric corner radii (`6/8/12/14`), semantic red reserved strictly for losses/gaps/errors, 3-tier header ceilings, hairline-divided ledger containers, authentic brand logos, and useful explanatory UX copy.

## Running the Auditor

```bash
# Default balanced profile
python3 skills/ai-anti-slop/scripts/audit_anti_slop.py path/to/ui --strict

# Optional brutalist zero-border/zero-divider profile
python3 skills/ai-anti-slop/scripts/audit_anti_slop.py path/to/ui --profile strict-flat --strict
```

Use an optional `.antislop.json` in your UI root (or `--config`) to declare project palette tokens, isolated brand-asset modules, scoped helpers, chart `Canvas` files, and quantitative `Shape` primitives:

```json
{
  "profile": "balanced",
  "allowed_hex": ["000000", "0C0C0C", "F2F2F4", "4EBE96", "F05D72"],
  "brand_files": ["**/BrandIcons.swift", "**/LogoCatalog.tsx"],
  "brand_color_scopes": {
    "**/ChainGrid.swift": ["struct ChainGridIcon"]
  },
  "chart_files": ["**/TimelineCanvasView.swift"],
  "chart_shapes": ["DiagonalStripeShape", "VerticalStripeShape"]
}
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
