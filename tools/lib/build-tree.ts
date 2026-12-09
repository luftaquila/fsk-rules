import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

// Writes only the files whose content changed, so npm run serve's watchers react to real changes.
// prune then removes the files this run did not write.
export function buildTree(root: string) {
  const written = new Set<string>();
  const put = (path: string, data: string | Buffer) => {
    const destination = join(root, path);
    written.add(destination);
    if (existsSync(destination) && readFileSync(destination).equals(Buffer.from(data))) return;
    mkdirSync(dirname(destination), { recursive: true });
    writeFileSync(destination, data);
  };
  const prune = (keep: string[] = []) => {
    const skip = new Set(keep.map((path) => join(root, path)));
    const walk = (dir: string) => {
      for (const e of readdirSync(dir, { withFileTypes: true })) {
        const path = join(dir, e.name);
        if (skip.has(path)) continue;
        if (e.isDirectory()) walk(path);
        else if (!written.has(path)) rmSync(path);
      }
    };
    walk(root);
  };
  return { put, prune };
}
