import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import subsetFont from "subset-font";
import { FONTS } from "./paths.ts";

// VitePress asks for 400, 500, 600 and 700; 600 takes Bold.
const WEIGHTS = [
  ["Pretendard-Regular", 400],
  ["Pretendard-Medium", 500],
  ["Pretendard-Bold", 700],
] as const;

// Always kept: Latin, punctuation, and the Hangul jamo shown while typing a search.
const ALWAYS = [
  [0x20, 0x7e],
  [0xa0, 0xff],
  [0x2000, 0x206f],
  [0x3131, 0x318e],
];

// The dev server takes the whole fonts, so nothing is subset on each save.
export const wholeWebFonts = () =>
  WEIGHTS.map(([name, weight]) => ({ file: `${name}.ttf`, weight }));

export async function writeWebFonts(text: string, dir: string) {
  const chars = new Set(text);
  for (const [from, to] of ALWAYS)
    for (let c = from; c <= to; c++) chars.add(String.fromCodePoint(c));
  const keep = [...chars].sort().join("");
  return Promise.all(
    WEIGHTS.map(async ([name, weight]) => {
      const file = `${name}.woff2`;
      const font = readFileSync(join(FONTS, `${name}.ttf`));
      writeFileSync(join(dir, file), await subsetFont(font, keep, { targetFormat: "woff2" }));
      return { file, weight };
    }),
  );
}
