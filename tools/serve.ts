import { spawn, type ChildProcess } from "node:child_process";
import { watch } from "node:fs";
import { basename, join } from "node:path";
import { createInterface } from "node:readline";
import { fetchTools } from "./fetch.ts";
import { CONFIG, FONTS, IMAGES, ROOT, SOURCE } from "./lib/paths.ts";

// Live preview with the VitePress dev server and typst watch; not the published build.
const WEB = join(ROOT, ".build/dev/web");
const PDF = join(ROOT, ".build/dev/pdf");

const children: ChildProcess[] = [];
let stopping = false;
const stop = (code: number) => {
  stopping = true;
  process.exit(code);
};
// Also on an uncaught error, so the dev server does not keep the port.
process.on("exit", () => {
  for (const child of children) child.kill();
});
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));

// A new process each time, so edits to tools/lib apply from the next save.
const generate = (script: string) =>
  new Promise<boolean>((done) =>
    spawn(process.execPath, [join(ROOT, "tools", script), "--dev"], { cwd: ROOT, stdio: "inherit" })
      .on("error", () => done(false))
      .on("exit", (code) => done(code === 0)),
  );
// Returns what failed, empty when both succeeded.
const generateAll = async () => {
  const start = performance.now();
  const [web, pdf] = await Promise.all([generate("web.ts"), generate("pdf.ts")]);
  const failed = [!web && "웹", !pdf && "PDF"].filter(Boolean).join(", ");
  if (!failed) console.log(`[serve] 생성 ${((performance.now() - start) / 1000).toFixed(2)} s`);
  return failed;
};

let timer: ReturnType<typeof setTimeout> | undefined;
// Set while a generation runs; a save meanwhile sets again, and one more run follows.
let running = true;
let again = false;
const update = async () => {
  if (running) {
    again = true;
    return;
  }
  running = true;
  do {
    again = false;
    const failed = await generateAll();
    if (failed) console.log(`[serve] ${failed} 생성 실패: 이전 내용을 계속 표시합니다`);
  } while (again);
  running = false;
};
// Editors save in bursts; one run follows the last event.
const schedule = () => {
  clearTimeout(timer);
  timer = setTimeout(update, 50);
};
// Only the files the generators read, so editor swap files and .DS_Store start nothing.
const watched: [string, boolean, RegExp][] = [
  [ROOT, false, new RegExp(`^${SOURCE.replace(/\./g, "\\.")}$`)],
  [CONFIG, true, /\.(ya?ml|typ)$/],
  [join(ROOT, IMAGES), true, /\.(png|jpe?g)$/i],
  [join(ROOT, "tools/typst"), true, /\.(typ|lua)$/],
];
// Before the first generation, so a save during it is not missed.
for (const [dir, recursive, accept] of watched)
  watch(dir, { recursive }, (_, file) => {
    if (file && !basename(file).startsWith(".") && accept.test(basename(file))) schedule();
  }).on("error", (error) => {
    console.error(`[serve] ${dir} 감시 실패: ${error.message}`);
    stop(1);
  });

const { typst } = await fetchTools();
const failed = await generateAll();
if (failed) {
  console.error(`[serve] ${failed} 생성 실패: 오류를 고친 뒤 다시 실행하세요`);
  stop(1);
}

const start = (name: string, command: string, args: string[], show = (_: string) => true) => {
  const child = spawn(command, args, { cwd: ROOT, stdio: ["ignore", "pipe", "pipe"] });
  for (const stream of [child.stdout!, child.stderr!])
    createInterface({ input: stream }).on("line", (line) => {
      if (show(line)) console.log(`[${name}] ${line}`);
    });
  child.on("error", (error) => {
    console.error(`[serve] ${name} 실행 실패: ${error.message}`);
    stop(1);
  });
  child.on("exit", (code, signal) => {
    if (stopping) return;
    console.error(`[serve] ${name} 프로세스 종료 (${code ?? signal})`);
    stop(1);
  });
  children.push(child);
};
// Arguments after npm run serve -- go to the VitePress dev server, such as --host or --port.
start("web", process.execPath,
  [join(ROOT, "node_modules/vitepress/bin/vitepress.js"), "dev", WEB, ...process.argv.slice(2)]);
// Piped, typst repeats its status block on each compile; keep the result lines and diagnostics.
start(
  "pdf",
  typst,
  ["watch", "--root", PDF, "--ignore-system-fonts", "--font-path", FONTS,
    join(PDF, SOURCE.replace(/\.md$/, ".typ")), join(WEB, "public/rules.pdf")],
  (line) => line.trim() !== "" && !/^(watching|writing to) |compiling \.\.\.$/.test(line),
);

running = false;
if (again) update();
