import type { WebFormat } from "./web-format.ts";

export function chipColors(chip: WebFormat["chips"][string]) {
  const dark = chip.dark || chip;
  return `--chip-light-ink:${chip.color};--chip-light-fill:${chip.background};--chip-light-edge:${chip.border};--chip-dark-ink:${dark.color};--chip-dark-fill:${dark.background};--chip-dark-edge:${dark.border}`;
}

/** In the text's font: `centerY` raises the box's middle that fraction of the text size. */
export function chipStyle(
  chip: WebFormat["chips"][string],
  style: WebFormat["chipStyle"],
) {
  const shift =
    style.centerY === undefined
      ? `${style.offsetY}px`
      : `calc(.5ex - ${style.centerY}em + ${style.offsetY}px)`;
  return `${chipColors(chip)};display:inline-flex;align-items:center;white-space:nowrap;vertical-align:middle;transform:translateY(${shift});padding:${style.paddingY}px ${style.paddingX}px;border-width:${style.borderWidth}px;border-style:solid;border-color:var(--chip-edge,var(--chip-light-edge));border-radius:${style.radius}px;color:var(--chip-ink,var(--chip-light-ink));background-color:var(--chip-fill,var(--chip-light-fill));text-indent:0;text-shadow:none;box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact`;
}

export function chipLabelStyle(
  chip: WebFormat["chips"][string],
  style: WebFormat["chipStyle"],
) {
  return `display:inline-block;font:${style.fontWeight} 12px/${style.lineHeight} "Document Chip","Pretendard",sans-serif;letter-spacing:0;transform:translate(${chip.textOffsetX}px,${chip.textOffsetY}px)`;
}

const darkPalette =
  "--chip-ink:var(--chip-dark-ink);--chip-fill:var(--chip-dark-fill);--chip-edge:var(--chip-dark-edge)";
// The selectors outrank VitePress's plain blockquote rules.
const quote = ".vp-doc blockquote[data-chip-quote]";
const quoteCss = `${quote}{margin:1em 0;padding:.75em 1em;border:0;border-left:3px solid color-mix(in srgb,var(--chip-edge,var(--chip-light-edge)) 55%,transparent);border-radius:4px;background-color:color-mix(in srgb,var(--chip-fill,var(--chip-light-fill)) 55%,transparent);color:inherit;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.vp-doc blockquote[data-chip-quote]>*{color:inherit;font-size:inherit}
.vp-doc blockquote[data-chip-quote]>:first-child{margin-top:0}
.vp-doc blockquote[data-chip-quote]>:last-child{margin-bottom:0}
.vp-doc li>blockquote[data-chip-quote]{margin:.2em 0;padding:.3em .8em}`;
const themed = (scope: string) =>
  ["[data-document-chip]", "[data-chip-quote]"].map((s) => scope + s).join(",");
// VitePress marks the dark appearance with :root.dark.
export const chipThemeCss = `${quoteCss}
${themed(":root.dark ")}{${darkPalette}}
@media print{${themed("")}{--chip-ink:var(--chip-light-ink)!important;--chip-fill:var(--chip-light-fill)!important;--chip-edge:var(--chip-light-edge)!important}}`;

const chipFonts = [
  [500, "Pretendard-Medium.ttf"],
  [700, "Pretendard-Bold.ttf"],
] as const;
export const chipFontFiles = chipFonts.map(([, file]) => file);
export const chipFontCss = (base: string) =>
  chipFonts
    .map(
      ([weight, file]) =>
        `@font-face{font-family:"Document Chip";src:url("${base}${file}") format("truetype");font-style:normal;font-weight:${weight};font-display:block}`,
    )
    .join("");
