import { spawnSync } from "node:child_process";
import {
  copyFileSync,
  cpSync,
  existsSync,
  mkdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { parse, stringify } from "yaml";
import { chipInk, chipLabels, chipOf, readChips } from "./lib/chips.ts";
import { numberDocument } from "./lib/document-numbering.ts";
import { CONFIG, FONTS, IMAGES, ROOT, SOURCE } from "./lib/paths.ts";
import { PANDOC, TYPST } from "./fetch.ts";

const BUILD = join(ROOT, ".build/pdf");
const ENGINE = join(BUILD, ".engine");
const TYPST_DIR = join(ROOT, "tools/typst");
const output = resolve(process.argv[2] || join(ROOT, "out/rules.pdf"));

/** The pinned tool from .tools/bin (node tools/fetch.ts), or else from PATH. */
function tool(name: string, expected: string) {
  const local = join(ROOT, ".tools/bin", name);
  const command = existsSync(local) ? local : name;
  const run = spawnSync(command, ["--version"], { encoding: "utf8" });
  if (run.error || !run.stdout.startsWith(expected))
    throw new Error(
      `${name} ${expected.trim()}이 필요합니다 (make tools). 찾은 것: ${run.stdout?.split("\n")[0] || "없음"}`,
    );
  return command;
}

function run(command: string, args: string[], cwd: string) {
  const result = spawnSync(command, args, { cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  if (result.error) throw result.error;
  const messages = (result.stderr + result.stdout).trim();
  if (result.status !== 0) throw new Error(`${basename(command)} 실패:\n${messages}`);
  if (messages) console.warn(messages);
}

const FRONT = /^---\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/;
const PDF_SETTINGS = ["title", "year", "subtitle", "date", "date-format", "lang", "toc", "toc-depth", "toc-title"];
const WEB_SETTINGS = ["split-level"];

function formatDate(day: Date, style: string) {
  const y = day.getUTCFullYear(), m = day.getUTCMonth() + 1, d = day.getUTCDate();
  const weekday = "월화수목금토일"[(day.getUTCDay() + 6) % 7];
  return ({
    full: `${y}년 ${m}월 ${d}일 ${weekday}요일`,
    long: `${y}년 ${m}월 ${d}일`,
    medium: `${y}. ${m}. ${d}.`,
    short: `${String(y % 100).padStart(2, "0")}. ${m}. ${d}.`,
  } as Record<string, string>)[style];
}

function metadata(front: Record<string, any>) {
  for (const k of Object.keys(front).filter((k) => ![...PDF_SETTINGS, ...WEB_SETTINGS].includes(k)).sort())
    console.warn(`WARNING: Setting ${k} is not used`);
  const data: Record<string, any> = {};
  for (const k of PDF_SETTINGS) if (k in front && k !== "date-format" && k !== "year") data[k] = front[k];
  if (data.title != null && front.year != null) data.title = `${data.title} ${front.year}`;
  let date: unknown = data.date;
  if (typeof date === "string" && ["today", "now", "last-modified"].includes(date.trim()))
    date = new Date(new Date().toISOString().slice(0, 10));
  if (typeof date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(date.trim())) date = new Date(date.trim());
  const style = front["date-format"];
  if (date instanceof Date) {
    if (["full", "long", "medium", "short"].includes(style)) data.date = formatDate(date, style);
    else {
      if (style) console.warn(`WARNING: date-format ${style} is not supported; the date is written as ${date.toISOString().slice(0, 10)}`);
      data.date = date.toISOString().slice(0, 10);
    }
  }
  data["toc-depth"] ??= 3;
  data["toc-title"] ??= "목차";
  return data;
}

const pandoc = tool("pandoc", `pandoc ${PANDOC}\n`);
const typst = tool("typst", `typst ${TYPST} `);
for (const font of ["Pretendard-Regular.ttf", "Pretendard-Medium.ttf", "Pretendard-Bold.ttf"])
  if (!existsSync(join(FONTS, font))) throw new Error(`fonts/${font}이 없습니다`);

rmSync(BUILD, { recursive: true, force: true });
mkdirSync(BUILD, { recursive: true });
copyFileSync(join(ROOT, SOURCE), join(BUILD, SOURCE));
cpSync(join(ROOT, IMAGES), join(BUILD, IMAGES), { recursive: true });
cpSync(TYPST_DIR, ENGINE, { recursive: true });
const source = readFileSync(join(BUILD, SOURCE), "utf8");
const front = FRONT.exec(source);
writeFileSync(
  join(ENGINE, "document-numbering.json"),
  JSON.stringify(numberDocument(source, parse(readFileSync(join(CONFIG, "numbering.yml"), "utf8")))),
);
const chips = readChips();
const ink = chipInk();
writeFileSync(
  join(ENGINE, "chips.json"),
  JSON.stringify(
    Object.fromEntries(
      [...chipLabels(source)].map((label) => {
        const { color, background } = chipOf(chips, label);
        return [label, { color, background, shift: ink.inkShift(label), rise: ink.inkMiddle(label) - ink.capHeight / 2 }];
      }),
    ),
  ),
);
const template = join(ENGINE, "template");
mkdirSync(template);
copyFileSync(join(TYPST_DIR, "template.typ"), join(template, "template.typ"));
copyFileSync(join(CONFIG, "pdf-style.typ"), join(template, "typst-template.typ"));
copyFileSync(join(CONFIG, "pdf-settings.typ"), join(template, "typst-show.typ"));
writeFileSync(join(ENGINE, "metadata.yml"), stringify(metadata((front && parse(front[1])) || {})));
writeFileSync(join(ENGINE, "input.md"), front ? source.slice(front[0].length) : source);
const main = join(BUILD, SOURCE.replace(/\.md$/, ".typ"));
// @ stays text: no citations.
run(pandoc, [join(ENGINE, "input.md"), "-f", "markdown-citations", "-t", "typst", "-s",
  "--template", join(template, "template.typ"), "--wrap=none", "--syntax-highlighting=none",
  "--metadata-file", join(ENGINE, "metadata.yml"), "-L", join(ENGINE, "filter.lua"), "-o", main], BUILD);
mkdirSync(dirname(output), { recursive: true });
run(typst, ["compile", "--root", BUILD, "--ignore-system-fonts", "--font-path", FONTS, main, output], ROOT);
console.log(relative(process.cwd(), output) || output);
