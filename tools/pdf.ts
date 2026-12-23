import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { parseArgs } from "node:util";
import { parse, stringify } from "yaml";
import { chipInk, chipLabels, chipOf, readChips } from "./lib/chips.ts";
import { documentDate } from "./lib/document-date.ts";
import { numberDocument } from "./lib/document-numbering.ts";
import { imagePaths } from "./lib/images.ts";
import { buildTree } from "./lib/build-tree.ts";
import { CONFIG, FONTS, ROOT, SOURCE } from "./lib/paths.ts";
import { fetchTools } from "./fetch.ts";

const { values, positionals } = parseArgs({
  // For npm run serve: no fresh folder and no typst compile, which typst watch does.
  options: { dev: { type: "boolean", default: false } },
  allowPositionals: true,
});
const BUILD = join(ROOT, values.dev ? ".build/dev/pdf" : ".build/pdf");
const ENGINE = join(BUILD, ".engine");
const TYPST_DIR = join(ROOT, "tools/typst");
const output = resolve(positionals[0] || join(ROOT, "output/rules.pdf"));

function run(command: string, args: string[], cwd: string) {
  const result = spawnSync(command, args, { cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  if (result.error) throw result.error;
  const messages = (result.stderr + result.stdout).trim();
  if (result.status !== 0) throw new Error(`${basename(command)} 실패:\n${messages}`);
  if (messages) console.warn(messages);
}

const FRONT = /^---\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/;
const PDF_SETTINGS = ["title", "year", "subtitle", "label", "logo", "date", "date-format", "lang", "toc", "toc-depth", "toc-title"];
const WEB_SETTINGS = ["short-title", "split-level"];

function metadata(front: Record<string, any>) {
  for (const k of Object.keys(front).filter((k) => ![...PDF_SETTINGS, ...WEB_SETTINGS].includes(k)).sort())
    console.warn(`WARNING: Setting ${k} is not used`);
  const data: Record<string, any> = {};
  for (const k of PDF_SETTINGS) if (k in front && k !== "date-format") data[k] = front[k];
  if ("date" in data) data.date = documentDate(data.date, front["date-format"]);
  data["toc-depth"] ??= 3;
  data["toc-title"] ??= "목차";
  return data;
}

const { pandoc, typst } = await fetchTools();
for (const font of ["Pretendard-Regular.ttf", "Pretendard-Medium.ttf", "Pretendard-Bold.ttf"])
  if (!existsSync(join(FONTS, font))) throw new Error(`assets/fonts/${font}이 없습니다`);

if (!values.dev) rmSync(BUILD, { recursive: true, force: true });
const { put, prune } = buildTree(BUILD);
const source = readFileSync(join(ROOT, SOURCE), "utf8");
const front = FRONT.exec(source);
const typstFiles = readdirSync(TYPST_DIR, { recursive: true, encoding: "utf8" })
  .filter((path) => statSync(join(TYPST_DIR, path)).isFile());
const numbering = JSON.stringify(
  numberDocument(source, parse(readFileSync(join(CONFIG, "numbering.yml"), "utf8"))),
);
const chips = readChips();
const ink = chipInk();
const chipStyles = JSON.stringify(
  Object.fromEntries(
    [...chipLabels(source)].map((label) => {
      const { color, background } = chipOf(chips, label);
      return [label, { color, background, shift: ink.inkShift(label), rise: ink.inkMiddle(label) - ink.capHeight / 2 }];
    }),
  ),
);

// What pandoc reads: the filter, the template with its partials, the metadata and the text.
put(".engine/filter.lua", readFileSync(join(TYPST_DIR, "filter.lua")));
const template = join(ENGINE, "template");
put(".engine/template/template.typ", readFileSync(join(TYPST_DIR, "template.typ")));
put(".engine/template/typst-template.typ", readFileSync(join(CONFIG, "pdf-style.typ")));
put(".engine/template/typst-show.typ", readFileSync(join(CONFIG, "pdf-settings.typ")));
put(".engine/metadata.yml", stringify(metadata((front && parse(front[1])) || {})));
put(".engine/input.md", front ? source.slice(front[0].length) : source);
const converted = join(ENGINE, "converted.typ");
// @ stays text: no citations.
run(pandoc, [join(ENGINE, "input.md"), "-f", "markdown-citations", "-t", "typst", "-s",
  "--template", join(template, "template.typ"), "--wrap=none", "--syntax-highlighting=none",
  "--metadata-file", join(ENGINE, "metadata.yml"), "-L", join(ENGINE, "filter.lua"), "-o", converted], BUILD);

// What typst reads, written together once pandoc succeeds, so typst watch never sees a mix.
put(SOURCE, source);
for (const path of imagePaths()) put(path, readFileSync(join(ROOT, path)));
const logo = front && parse(front[1])?.logo;
if (logo) put(logo, readFileSync(join(ROOT, logo)));
for (const path of typstFiles) put(join(".engine", path), readFileSync(join(TYPST_DIR, path)));
put(".engine/document-numbering.json", numbering);
put(".engine/chips.json", chipStyles);
const main = join(BUILD, SOURCE.replace(/\.md$/, ".typ"));
put(relative(BUILD, main), readFileSync(converted));
if (values.dev) prune();
else {
  mkdirSync(dirname(output), { recursive: true });
  run(typst, ["compile", "--root", BUILD, "--ignore-system-fonts", "--font-path", FONTS, main, output], ROOT);
  console.log(relative(process.cwd(), output) || output);
}
