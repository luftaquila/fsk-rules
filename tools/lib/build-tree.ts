import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, normalize } from "node:path";

// Writes only changed files, for serve's watchers. prune drops stale files this tool wrote.
export function buildTree(root: string) {
  // Beside the tree, not in it, so no watcher sees it change.
  const list = `${root}.files.json`;
  const written = new Set<string>();
  const put = (path: string, data: string | Buffer) => {
    const name = normalize(path);
    written.add(name);
    const destination = join(root, name);
    if (existsSync(destination) && readFileSync(destination).equals(Buffer.from(data))) return;
    mkdirSync(dirname(destination), { recursive: true });
    writeFileSync(destination, data);
  };
  const prune = () => {
    const previous: string[] = existsSync(list) ? JSON.parse(readFileSync(list, "utf8")) : [];
    for (const name of previous) if (!written.has(name)) rmSync(join(root, name), { force: true });
    writeFileSync(list, JSON.stringify([...written].sort()));
  };
  return { put, prune };
}
