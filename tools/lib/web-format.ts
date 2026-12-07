import { parse } from "yaml";
import { z } from "zod";

const colour = z.string().regex(/^#[\da-f]{6}$/i);
const chipPalette = z
  .object({ color: colour, background: colour, border: colour })
  .strict();
const pattern = z.string().refine((s) => {
  try {
    new RegExp(s, "u");
    return true;
  } catch {
    return false;
  }
}, "Use a regular expression");
export const webFormatSchema = z
  .object({
    shortTitle: z.string().min(1).max(40).optional(),
    slugs: z
      .record(z.string().min(1), z.string().regex(/^[A-Za-z0-9-]+$/))
      .default({}),
    chips: z
      .record(
        z.string().regex(/^[\p{L}\p{N} _-]{1,40}$/u),
        chipPalette.extend({
          // A regular expression for whole labels (20[0-9][0-9]년 도입), in place of the name.
          match: pattern.optional(),
          dark: chipPalette.optional(),
          textOffsetX: z.number().min(-4).max(4).default(0),
          textOffsetY: z.number().min(-4).max(4).default(0),
        }),
      )
      .default({}),
    chipStyle: z
      .object({
        fontWeight: z.union([z.literal(500), z.literal(700)]).default(700),
        lineHeight: z.number().min(1).max(2).default(1.2),
        paddingX: z.number().min(0).max(20).default(5),
        paddingY: z.number().min(0).max(10).default(1),
        radius: z.number().min(0).max(20).default(4),
        borderWidth: z.number().min(0).max(4).default(1),
        offsetY: z.number().min(-8).max(8).default(-1.5),
        // Height of the chip's middle above the baseline, as a fraction of the text size.
        centerY: z.number().min(0).max(1).optional(),
      })
      .strict()
      .prefault({}),
  })
  .strict();
export type WebFormat = z.infer<typeof webFormatSchema>;
export type Chip = WebFormat["chips"][string];

export function readWebFormat(source?: string): WebFormat {
  const result = webFormatSchema.safeParse(parse(source ?? "{}") ?? {});
  if (!result.success)
    throw new Error(`config/web.yml 오류:\n${z.prettifyError(result.error)}`);
  return result.data;
}

/** A chip whose `match` fits the label comes before the one of that name. */
export function chipFinder(format: WebFormat) {
  const chips = Object.entries(format.chips).map(
    ([name, chip]) =>
      [chip.match ? new RegExp(`^(?:${chip.match})$`, "u") : name, chip] as const,
  );
  return (label: string): Chip | undefined =>
    chips.find(([m]) => (typeof m === "string" ? m === label : m.test(label)))?.[1];
}
