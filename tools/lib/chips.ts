import { readFileSync } from "node:fs";
import { join } from "node:path";
import { parse } from "yaml";
import { z } from "zod";
import { readFontInk } from "./font-ink.ts";
import { CONFIG, FONTS } from "./paths.ts";

const colour = z.string().regex(/^#[\da-f]{6}$/i);
const palette = z.object({ color: colour, background: colour }).strict();
const chip = palette.extend({ dark: palette.optional() }).strict();
const chipsSchema = z
  .object({ default: chip, chips: z.record(z.string().min(1), chip).default({}) })
  .strict();
export type Chip = z.infer<typeof chip>;
export type Chips = z.infer<typeof chipsSchema>;

export function readChips(): Chips {
  const result = chipsSchema.safeParse(parse(readFileSync(join(CONFIG, "chips.yml"), "utf8")) ?? {});
  if (!result.success) throw new Error(`config/chips.yml 오류:\n${z.prettifyError(result.error)}`);
  return result.data;
}

export const chipOf = (chips: Chips, label: string): Chip => chips.chips[label] ?? chips.default;

export const CHIP_FONT = "Pretendard-Medium.ttf";
export const chipInk = () => readFontInk(join(FONTS, CHIP_FONT));

/** Links' and images' brackets too: the PDF matches chips in the typeset text. */
export const chipLabels = (markdown: string) =>
  new Set([...markdown.matchAll(/\[([^\]\n]+)\]/g)].map((m) => m[1]));
