import { parse } from "yaml";
import { z } from "zod";

export const webFormatSchema = z
  .object({
    shortTitle: z.string().min(1).max(40).optional(),
    slugs: z
      .record(z.string().min(1), z.string().regex(/^[A-Za-z0-9-]+$/))
      .default({}),
  })
  .strict();
export type WebFormat = z.infer<typeof webFormatSchema>;

export function readWebFormat(source?: string): WebFormat {
  const result = webFormatSchema.safeParse(parse(source ?? "{}") ?? {});
  if (!result.success)
    throw new Error(`config/web.yml 오류:\n${z.prettifyError(result.error)}`);
  return result.data;
}
