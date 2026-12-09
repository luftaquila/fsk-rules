import { chipOf, type Chip, type Chips } from "./chips.ts";
import type { FontInk } from "./font-ink.ts";

export function chipColors(chip: Chip) {
  const dark = chip.dark || chip;
  return `--chip-light-ink:${chip.color};--chip-light-fill:${chip.background};--chip-dark-ink:${dark.color};--chip-dark-fill:${dark.background}`;
}

// MIDDLE: the middle of Pretendard's Hangul above the baseline (em), as in the PDF.
const SIZE = 12;
const MIDDLE = 0.355;

/** Placed in whole pixels like the text, or chip and text round apart line by line. */
export function chipRenderer(chips: Chips, ink: FontInk) {
  const ascent = Math.round(ink.ascent * SIZE), descent = Math.round(ink.descent * SIZE);
  // From the label's baseline up to the middle of the box.
  const lift = (ascent - descent) / 2;
  const px = (n: number) => `${+n.toFixed(3)}px`;
  return (label: string, escape: (s: string) => string) => {
    const box = `${chipColors(chipOf(chips, label))};display:inline-block;vertical-align:round(${MIDDLE}em - ${px(lift)}, 1px);line-height:0;padding:3px 8px;border-radius:6px;color:var(--chip-ink,var(--chip-light-ink));background-color:var(--chip-fill,var(--chip-light-fill));white-space:nowrap;text-indent:0;text-shadow:none;box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact`;
    const text = `display:inline-block;font:500 ${SIZE}px/${ascent + descent}px "Document Chip","Pretendard",sans-serif;letter-spacing:0;transform:translate(${px(SIZE * ink.inkShift(label))},${px(SIZE * ink.inkMiddle(label) - lift)})`;
    return `<span data-document-chip="${escape(label)}" style="${escape(box)}"><span style="${escape(text)}">${escape(label)}</span></span>`;
  };
}

const darkPalette = "--chip-ink:var(--chip-dark-ink);--chip-fill:var(--chip-dark-fill)";
// The selectors outrank VitePress's plain blockquote rules.
const quote = ".vp-doc blockquote[data-chip-quote]";
const quoteCss = `${quote}{margin:1em 0;padding:.75em 1em;border:0;border-left:3px solid color-mix(in srgb,var(--chip-ink,var(--chip-light-ink)) 55%,transparent);border-radius:4px;background-color:color-mix(in srgb,var(--chip-fill,var(--chip-light-fill)) 55%,transparent);color:inherit;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.vp-doc blockquote[data-chip-quote]>*{color:inherit;font-size:inherit}
.vp-doc blockquote[data-chip-quote]>:first-child{margin-top:0}
.vp-doc blockquote[data-chip-quote]>:last-child{margin-bottom:0}
.vp-doc li>blockquote[data-chip-quote]{margin:.2em 0;padding:.3em .8em}`;
const themed = (scope: string) =>
  ["[data-document-chip]", "[data-chip-quote]"].map((s) => scope + s).join(",");
// VitePress marks the dark appearance with :root.dark.
export const chipThemeCss = `${quoteCss}
${themed(":root.dark ")}{${darkPalette}}
@media print{${themed("")}{--chip-ink:var(--chip-light-ink)!important;--chip-fill:var(--chip-light-fill)!important}}`;

// font-display: block, as a fallback face would sit off-centre.
export const chipFontCss = (url: string, format = "woff2") =>
  `@font-face{font-family:"Document Chip";src:url("${url}") format("${format}");font-style:normal;font-weight:500;font-display:block}`;
