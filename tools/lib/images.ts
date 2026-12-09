import { readdirSync } from "node:fs";
import { join } from "node:path";
import { IMAGES, ROOT } from "./paths.ts";

// Keyed with "/" on Windows too, as the rules write image paths.
export const imagePaths = (dir = IMAGES): string[] =>
  readdirSync(join(ROOT, dir), { withFileTypes: true }).flatMap((e) =>
    e.isDirectory()
      ? imagePaths(`${dir}/${e.name}`)
      : /\.(png|jpe?g)$/i.test(e.name)
        ? [`${dir}/${e.name}`]
        : [],
  );
