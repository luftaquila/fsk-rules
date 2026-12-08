import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import {
  chmodSync,
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const cache = join(root, ".tools/cache");
const bin = join(root, ".tools/bin");

export const PANDOC = "3.10";
export const TYPST = "0.15.1";
const platform = `${process.platform}-${process.arch}`;
const pandoc: Record<string, [string, string, string]> = {
  "darwin-arm64": [
    "pandoc-3.10-arm64-macOS.zip",
    "d9cad01d96ae774a0dc8c8c45bb1ad3e4c5ff2cc2e24f45958f5f9b7974aee34",
    "pandoc-3.10-arm64/bin/pandoc",
  ],
  "darwin-x64": [
    "pandoc-3.10-x86_64-macOS.zip",
    "6334f4d9af7c9e37e761dfad56fa5507685f6d29724ebf31c4be6d5c654a3161",
    "pandoc-3.10-x86_64/bin/pandoc",
  ],
  "linux-arm64": [
    "pandoc-3.10-linux-arm64.tar.gz",
    "55413dfb0c1aec861641fe858f1f73e84848f3db497b1c0c02e62887ea76f4a4",
    "pandoc-3.10/bin/pandoc",
  ],
  "linux-x64": [
    "pandoc-3.10-linux-amd64.tar.gz",
    "e0f8af62d0f267d22baa5bcefe6d5dda3a097ccc60de794b759fe03159923244",
    "pandoc-3.10/bin/pandoc",
  ],
};
const typst: Record<string, [string, string, string]> = {
  "darwin-arm64": [
    "typst-aarch64-apple-darwin.tar.xz",
    "48f62ed034aa3a7978309579ac6ca00045e2ef0da73114e8af27cfd8e74dc05a",
    "typst-aarch64-apple-darwin/typst",
  ],
  "darwin-x64": [
    "typst-x86_64-apple-darwin.tar.xz",
    "7f9fdd9584866245de9a79e0add8f9236fae6f40a8a45e2c4771ccc14db4e0fa",
    "typst-x86_64-apple-darwin/typst",
  ],
  "linux-arm64": [
    "typst-aarch64-unknown-linux-musl.tar.xz",
    "5aa8d74a3d906e60ea12a66ac2f37f8eef1b14cbad7182a745e393a10c23dcee",
    "typst-aarch64-unknown-linux-musl/typst",
  ],
  "linux-x64": [
    "typst-x86_64-unknown-linux-musl.tar.xz",
    "a6d077d0a95eed5a2eba715b2dae06be954f624ccbf85758a03f389ded33118c",
    "typst-x86_64-unknown-linux-musl/typst",
  ],
};
const sha256 = (bytes: Uint8Array) =>
  createHash("sha256").update(bytes).digest("hex");

async function download(url: string, hash: string) {
  const file = join(cache, url.split("/").pop()!);
  if (existsSync(file) && sha256(readFileSync(file)) === hash) return file;
  console.log(`내려받는 중: ${url}`);
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (sha256(bytes) !== hash)
    throw new Error(`${url}: SHA-256 불일치 (${sha256(bytes)})`);
  mkdirSync(cache, { recursive: true });
  writeFileSync(file, bytes);
  return file;
}

function extract(archive: string, member: string, dest: string) {
  const work = join(cache, "extract");
  rmSync(work, { recursive: true, force: true });
  mkdirSync(work, { recursive: true });
  if (archive.endsWith(".zip"))
    execFileSync("unzip", ["-q", "-o", archive, member, "-d", work]);
  else execFileSync("tar", ["-xf", archive, "-C", work, member]);
  copyFileSync(join(work, member), dest);
  rmSync(work, { recursive: true, force: true });
}

const version = (tool: string) => {
  try {
    return execFileSync(join(bin, tool), ["--version"], { encoding: "utf8" });
  } catch {
    return "";
  }
};

export async function fetchTools() {
  for (const [tool, assets, release, expected] of [
    ["pandoc", pandoc, `https://github.com/jgm/pandoc/releases/download/${PANDOC}/`, `pandoc ${PANDOC}\n`],
    ["typst", typst, `https://github.com/typst/typst/releases/download/v${TYPST}/`, `typst ${TYPST} `],
  ] as const) {
    if (version(tool).startsWith(expected)) continue;
    const asset = assets[platform];
    if (!asset) throw new Error(`${tool}: ${platform}용 릴리스가 없습니다`);
    const [name, hash, member] = asset;
    mkdirSync(bin, { recursive: true });
    extract(await download(release + name, hash), member, join(bin, tool));
    chmodSync(join(bin, tool), 0o755);
    if (!version(tool).startsWith(expected))
      throw new Error(`${tool}: 설치한 파일의 버전이 ${expected.trim()}이 아닙니다`);
  }
  return { pandoc: join(bin, "pandoc"), typst: join(bin, "typst") };
}

if (import.meta.main) {
  await fetchTools();
  console.log(`pandoc ${PANDOC}, typst ${TYPST} 준비 완료`);
}
