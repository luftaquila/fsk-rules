import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { basename, dirname, extname, join, resolve } from "node:path";
import { parseArgs } from "node:util";
import sharp from "sharp";
import { parse } from "yaml";
import { documentDate } from "./lib/document-date.ts";
import { renderDocument } from "./lib/web-document.ts";
import { readWebFormat } from "./lib/web-format.ts";
import { chipFontCss, chipThemeCss } from "./lib/document-chips.ts";
import { popoverCss, popoverScript } from "./lib/popover.ts";
import { wholeWebFonts, writeWebFonts } from "./lib/web-fonts.ts";
import { buildTree } from "./lib/build-tree.ts";
import { singleFileScript, writeSingleFile } from "./lib/single-file.ts";
import { splitLevel, sidebarItems, type SidebarItem } from "./lib/sidebar.ts";
import { imagePaths } from "./lib/images.ts";
import { CONFIG, FONTS, ROOT, SOURCE } from "./lib/paths.ts";

const { values, positionals } = parseArgs({
  options: {
    base: { type: "string", default: "/" },
    // For npm run serve: no fresh folder, whole fonts, and no VitePress build.
    dev: { type: "boolean", default: false },
    // One HTML file of the site and the rules.pdf already built beside it.
    single: { type: "boolean", default: false },
  },
  allowPositionals: true,
});
const { single } = values;
const base = single ? "/" : values.base!.replace(/^\/?/, "/").replace(/\/?$/, "/");
const root = join(ROOT, values.dev ? ".build/dev/web" : single ? ".build/single" : ".build/web");
const output = resolve(positionals[0] || join(ROOT, single ? "output/rules.html" : "output"));
// VitePress empties this folder, so the PDF and the single HTML file are built after the site.
const dist = single ? join(ROOT, ".build/single-site") : output;
const pdfLink = `${base}rules.pdf`;
const singlePdf = join(dirname(output), "rules.pdf");
if (single && !existsSync(singlePdf))
  throw new Error(`${singlePdf}이 없습니다: node tools/pdf.ts를 먼저 실행하세요`);

const read = (name: string) =>
  existsSync(join(CONFIG, name)) ? readFileSync(join(CONFIG, name), "utf8") : undefined;
const format = readWebFormat(read("web.yml"));
const numbering = parse(read("numbering.yml") || "{}");
const file = { path: SOURCE, source: readFileSync(join(ROOT, SOURCE), "utf8") };
const front =
  parse(/^---\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/.exec(file.source)?.[1] ?? "") ?? {};
const withYear = (name: string) => (front.year == null ? name : `${front.year} ${name}`);
if (!front.title) throw new Error(`${SOURCE}의 머리말에 title이 없습니다`);
const title = withYear(String(front.title));
const escape = (s: string) =>
  s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
// KaTeX sets equation Hangul in a serif at 1.21em; .hangul_fallback restores the text face.
const siteCss = `.document-content{word-break:keep-all;overflow-wrap:break-word}.document-content .word{white-space:nowrap}.document-content li[data-marker]{position:relative;list-style:none}.document-content li[data-marker]::before{content:attr(data-marker);position:absolute;right:calc(100% + .5em);white-space:nowrap}.document-content .document-table{overflow:auto}.document-content .document-table table{width:100%;display:table}.document-content figure{margin:24px 0;text-align:center}.document-content figure img{max-width:100%;height:auto;margin:auto}.document-content figcaption{font-size:.9em;margin-top:8px}.document-content table caption{caption-side:bottom;font-size:.9em;margin-top:8px}.document-content .katex-display{overflow:auto}.document-content .katex .hangul_fallback{font-family:var(--vp-font-family-base);font-size:calc(1em / 1.21)}.VPLocalSearchBox .toggle-layout-button{display:none}`;
// A table with an empty header row is a grid: as many columns as fit, without the empty cells.
const emptyHead = ".document-content thead:not(:has(th:not(:empty)))";
const gridCss = `.document-content table:has(thead):not(:has(th:not(:empty))){display:block}${emptyHead}{display:none}${emptyHead}+tbody{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));padding:0 1px 1px 0;font-variant-numeric:tabular-nums}${emptyHead}+tbody tr{display:contents}${emptyHead}+tbody td{margin:0 -1px -1px 0;white-space:nowrap}${emptyHead}+tbody td:empty{display:none}`;
// Inverted in the dark theme, keeping the hues, so dark lettering stays readable.
const logoCss = `.document-content .document-logo{display:block;height:36px;width:auto;margin:64px 0 16px}.document-content p:has(~.document-logo){margin:20px 0 0;color:var(--vp-c-text-2)}.dark .document-logo{filter:invert(1) hue-rotate(180deg)}`;
// Font Awesome draws file-pdf below its viewBox.
const pdfIconCss = `.VPSocialLink svg{overflow:visible;transform:translateY(-.6px)}`;

if (!values.dev) rmSync(root, { recursive: true, force: true });
const { put, prune } = buildTree(root);
put("public/fonts/Pretendard-LICENSE.txt", readFileSync(join(FONTS, "Pretendard-LICENSE.txt")));

const media = new Map<string, string>();
const sizes = new Map<string, { width: number; height: number }>();
const images = await Promise.all(
  imagePaths().sort().map(async (path) => {
    const data = readFileSync(join(ROOT, path));
    const { width, height, format } = await sharp(data).metadata();
    // WebP holds the same pixels in fewer bytes.
    const webp = single && format === "png"
      ? await sharp(data).webp({ lossless: true, effort: 6 }).toBuffer()
      : undefined;
    const url = single
      ? `data:image/${webp ? "webp" : format};base64,${(webp ?? data).toString("base64")}`
      : `/images/${basename(path)}`;
    return { path, data, url, size: { width, height } };
  }),
);
for (const { path, data, url, size } of images) {
  if (!single) {
    const same = [...media].find(([, u]) => u === url);
    if (same) throw new Error(`그림 이름이 겹칩니다: ${same[0]}, ${path}`);
    put(join("public", url), data);
  }
  media.set(path, url);
  sizes.set(url, size);
}

const numberId = (number: string) => {
  const words = number.split(/\s+/).map((w) => format.slugs[w] ?? w);
  if (/[^\x00-\x7f]/.test(words.join("")))
    throw new Error(
      `"${number}"을 주소로 쓸 수 없습니다: config/web.yml의 slugs에 영문 이름을 정하세요`,
    );
  return words
    .join("-")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
};
const doc = renderDocument(file.source, {
  path: file.path,
  numberId,
  numbering,
  splitLevel: splitLevel(file.source),
  resource: (path, image, anchor) =>
    image
      ? media.get(path) || ""
      : path === file.path
        ? anchor || base
        : "",
  imageSize: (url) => sizes.get(url),
});
for (const w of doc.warnings) console.warn(`WARNING: ${w}`);
const slugs = new Map<(typeof doc.pages)[number], string>();
for (const page of doc.pages) {
  // rules.html is the single file.
  if (["index", "404", "rules"].includes(page.id))
    throw new Error(`페이지 주소로 쓸 수 없는 제목 id: ${page.id}`);
  slugs.set(page, page.id);
}
const links = new Map<string, string>();
// The page of each anchor, for the single file, whose address has only the anchor.
const owners: Record<string, string> = { "document-title": "index" };
for (const page of doc.pages)
  for (const m of page.html.matchAll(/\bid="([^"]+)"/g)) {
    links.set(file.path + "#" + m[1], `${base}${slugs.get(page)}.html#${m[1]}`);
    owners[m[1]] = slugs.get(page)!;
  }
const html = (value: string, path: string) =>
  value
    .replace(/href="#([^"]+)"/g, (all, id) =>
      links.has(path + "#" + id)
        ? `href="${escape(links.get(path + "#" + id)!)}"`
        : all,
    )
    .replace(
      /<h([1-6])\b([^>]*\bid="([^"]+)"[^>]*)>([\s\S]*?)<\/h\1>/g,
      (_, level, attrs, id, title) =>
        `<h${level}${attrs} tabindex="-1">${title}<a class="header-anchor" href="#${id}" aria-label="Permalink to this heading">​</a></h${level}>`,
    );
const writePage = (path: string, title: string, value: string) =>
  put(
    path,
    `---\ntitle: ${JSON.stringify(title)}\n---\n\n<div v-pre class="document-content">\n\n${html(value, file.path)}\n\n</div>\n`,
  );
// Under the title, as on the PDF cover: the date, then the logo in place of the subtitle.
let logo = "";
if (front.logo) {
  const data = readFileSync(join(ROOT, front.logo));
  const { width, height, format } = await sharp(data).metadata();
  const url = single
    ? `data:image/${format === "svg" ? "svg+xml" : format};base64,${data.toString("base64")}`
    : `/logo${extname(front.logo)}`;
  if (!single) put(join("public", url), data);
  logo = `<img class="document-logo" src="${url}" alt="${escape(String(front.subtitle ?? title))}" width="${width}" height="${height}">`;
}
const byline = [logo ? "" : front.subtitle, documentDate(front.date, front["date-format"])]
  .filter((value) => value != null && value !== "")
  .map((value) => `<p>${escape(String(value))}</p>`)
  .join("");
writePage(
  "index.md",
  title,
  `<h1 id="document-title">${escape(title)}</h1>` +
    byline +
    logo +
    (doc.pages.length ? doc.introduction : doc.html),
);
for (const page of doc.pages)
  writePage(`${slugs.get(page)}.md`, page.title, page.html);
const sidebar: SidebarItem[] = sidebarItems(
  doc.pages,
  (page) => `/${slugs.get(page)}`,
);

put(
  ".vitepress/theme/index.js",
  `import DefaultTheme from 'vitepress/theme-without-fonts';
import './style.css';
${doc.math ? "import 'katex/dist/katex.min.css';\n" : ""}${single ? singleFileScript(owners, pdfLink) : ""}${popoverScript}
export default {extends:DefaultTheme,enhanceApp({router,siteData}){
  if(typeof window === 'undefined')return;
  // detailedView only sets the first default; a reader's earlier choice is stored, so restore it.
  try{localStorage.setItem('vitepress:local-search-detailed-list','true')}catch{}
  referencePopovers(import.meta.env.BASE_URL${single ? ",singleFile(router,siteData)" : ""});
}${single ? ",setup:startSingleFile" : ""}};
`,
);
const configuration = {
  // From disk nothing can be preloaded or prefetched, and the single file holds every page.
  vite: { build: { assetsInlineLimit: 0, ...(single && { modulePreload: false }) } },
  ...(single && { router: { prefetchLinks: false } }),
  title,
  description: "",
  base,
  lang: "ko-KR",
  cleanUrls: false,
  ignoreDeadLinks: true,
  themeConfig: {
    siteTitle: front["short-title"] && escape(withYear(String(front["short-title"]))),
    nav: [],
    socialLinks: [
      {
        icon: { svg: readFileSync(join(ROOT, "tools/icons/file-pdf.svg"), "utf8").trim() },
        link: pdfLink,
        ariaLabel: "PDF 문서",
      },
    ],
    sidebar,
    search: {
      provider: "local",
      options: {
        detailedView: true,
        translations: {
          button: { buttonText: "검색", buttonAriaLabel: "문서 검색" },
          modal: {
            noResultsText: "검색 결과가 없습니다",
            resetButtonTitle: "검색어 지우기",
            footer: {
              selectText: "선택",
              navigateText: "이동",
              closeText: "닫기",
            },
          },
        },
      },
    },
    outline: { level: [1, 3], label: "이 페이지의 목차" },
    docFooter: { prev: "이전", next: "다음" },
    returnToTopLabel: "맨 위로",
    sidebarMenuLabel: "목차",
  },
};
put(
  ".vitepress/config.mjs",
  `export default ${JSON.stringify({ ...configuration, outDir: dist })};\n`,
);

const siteText = (dir: string): string =>
  readdirSync(dir, { withFileTypes: true })
    .map((e) =>
      e.isDirectory()
        ? e.name === "public" ? "" : siteText(join(dir, e.name))
        : /\.(md|mjs|js)$/.test(e.name) ? readFileSync(join(dir, e.name), "utf8") : "",
    )
    .join("");
// In the theme, not public/, so Vite gives the fonts content-hashed names.
const fontDir = join(root, ".vitepress/theme/fonts");
let fonts: { file: string; weight: number }[];
if (values.dev) {
  fonts = wholeWebFonts();
  for (const { file } of fonts) put(join(".vitepress/theme/fonts", file), readFileSync(join(FONTS, file)));
} else {
  mkdirSync(fontDir, { recursive: true });
  fonts = await writeWebFonts(siteText(root), fontDir);
}
const fontFormat = (file: string) => (file.endsWith(".ttf") ? "truetype" : "woff2");
const medium = fonts.find((f) => f.weight === 500)!.file;
put(
  ".vitepress/theme/style.css",
  fonts
    .map(({ file, weight }) => `@font-face{font-family:"Pretendard";src:url("./fonts/${file}") format("${fontFormat(file)}");font-style:normal;font-weight:${weight};font-display:swap}`)
    .join("") +
    `:root{--vp-font-family-base:"Pretendard",ui-sans-serif,system-ui,sans-serif,"Apple Color Emoji","Segoe UI Emoji","Segoe UI Symbol","Noto Color Emoji"}` +
    siteCss +
    gridCss +
    logoCss +
    pdfIconCss +
    chipFontCss(`./fonts/${medium}`, fontFormat(medium)) +
    chipThemeCss +
    popoverCss(base),
);

if (values.dev) prune();
else {
  rmSync(dist, { recursive: true, force: true });
  execFileSync(
    process.execPath,
    [join(ROOT, "node_modules/vitepress/bin/vitepress.js"), "build", root],
    { cwd: ROOT, stdio: ["ignore", "ignore", "inherit"] },
  );
  if (single) {
    await writeSingleFile(dist, singlePdf, output);
    console.log(output);
  } else console.log(`${dist} (base ${base})`);
}
