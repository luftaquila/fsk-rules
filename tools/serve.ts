import { spawn, type ChildProcess } from "node:child_process";
import { watch } from "node:fs";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { fetchTools } from "./fetch.ts";
import { CONFIG, FONTS, IMAGES, ROOT, SOURCE } from "./lib/paths.ts";

// Preview while editing: the VitePress dev server, and typst watch writing the PDF the site links.
// It is not the build: npm run build makes what is published.
const PORT = "8000";
const WEB = join(ROOT, ".build/dev/web");
const PDF = join(ROOT, ".build/dev/pdf");

const { typst } = await fetchTools();

// A new process each time, so edits to tools/lib apply from the next save.
const generate = (script: string) =>
  new Promise<boolean>((done) =>
    spawn(process.execPath, [join(ROOT, "tools", script), "--dev"], { cwd: ROOT, stdio: "inherit" })
      .on("exit", (code) => done(code === 0)),
  );
const generateAll = async () => {
  const start = performance.now();
  const [web, pdf] = await Promise.all([generate("web.ts"), generate("pdf.ts")]);
  const failed = [!web && "웹", !pdf && "PDF"].filter(Boolean).join(", ");
  const seconds = ((performance.now() - start) / 1000).toFixed(2);
  console.log(failed ? `[serve] ${failed} 생성 실패: 이전 내용을 계속 표시합니다` : `[serve] 생성 ${seconds} s`);
  return !failed;
};

if (!(await generateAll())) process.exit(1);

let stopping = false;
const children: ChildProcess[] = [];
const stop = (code: number) => {
  stopping = true;
  for (const child of children) child.kill();
  process.exit(code);
};
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));

const start = (name: string, command: string, args: string[], show = (_: string) => true) => {
  const child = spawn(command, args, { cwd: ROOT, stdio: ["ignore", "pipe", "pipe"] });
  for (const stream of [child.stdout!, child.stderr!])
    createInterface({ input: stream }).on("line", (line) => {
      if (show(line)) console.log(`[${name}] ${line}`);
    });
  child.on("exit", (code, signal) => {
    if (stopping) return;
    console.error(`[serve] ${name} 프로세스 종료 (${code ?? signal})`);
    stop(1);
  });
  children.push(child);
};
start("web", process.execPath, [join(ROOT, "node_modules/vitepress/bin/vitepress.js"), "dev", WEB, "--port", PORT]);
// Piped, typst repeats its status block on each compile; keep the result lines and diagnostics.
start(
  "pdf",
  typst,
  ["watch", "--root", PDF, "--ignore-system-fonts", "--font-path", FONTS,
    join(PDF, SOURCE.replace(/\.md$/, ".typ")), join(WEB, "public/rules.pdf")],
  (line) => line.trim() !== "" && !/^(watching|writing to) |compiling \.\.\.$/.test(line),
);

let timer: ReturnType<typeof setTimeout> | undefined;
let running = false;
let again = false;
const update = async () => {
  if (running) {
    again = true;
    return;
  }
  running = true;
  do {
    again = false;
    await generateAll();
  } while (again);
  running = false;
};
// Editors save in bursts; one run follows the last event.
const schedule = () => {
  clearTimeout(timer);
  timer = setTimeout(update, 50);
};
const watched: [string, boolean, (file: string) => boolean][] = [
  [ROOT, false, (file) => file === SOURCE],
  [CONFIG, true, () => true],
  [join(ROOT, IMAGES), true, (file) => /\.(png|jpe?g)$/i.test(file)],
  [join(ROOT, "tools/typst"), true, () => true],
];
for (const [dir, recursive, accept] of watched)
  watch(dir, { recursive }, (_, file) => {
    if (file && accept(file)) schedule();
  });
