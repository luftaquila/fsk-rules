import { join } from "node:path";
import { fileURLToPath } from "node:url";

export const ROOT = fileURLToPath(new URL("../..", import.meta.url));
export const SOURCE = "rules.md";
export const IMAGES = "images";
export const CONFIG = join(ROOT, "config");
export const FONTS = join(ROOT, "fonts");
