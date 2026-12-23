import MarkdownIt from "markdown-it";
import katex from "katex";
import { chipInk, chipOf, readChips } from "./chips.ts";
import { chipColors, chipRenderer } from "./document-chips.ts";
import type Token from "markdown-it/lib/token.mjs";
import {
  documentBody,
  numberTokens,
} from "./document-numbering.ts";
import {
  defaultNumbering,
  numberingSchema,
  type Numbering,
} from "./numbering.ts";

export interface WebDocumentOptions {
  /** The URL of a linked file (an image, or a page of the site with its #anchor). */
  resource: (path: string, image: boolean, hash: string) => string;
  /** The pixel size of an image by its URL, so its place is kept until it loads. */
  imageSize?: (url: string) => { width: number; height: number } | undefined;
  path: string;
  numbering?: Numbering;
  /** Pandoc's `split-level`: headings at it become pages, higher ones group them. */
  splitLevel?: number;
  /** The id of a numbered heading, from its number ("T 3.2.1" → "t-3-2-1"); else its label. */
  numberId?: (number: string) => string;
}
export interface DocumentHeading {
  id: string;
  text: string;
  level: number;
}
export function renderDocument(source: string, options: WebDocumentOptions) {
  const settings = numberingSchema.parse(
    options.numbering || defaultNumbering(),
  );
  const headings: DocumentHeading[] = [];
  const warnings = new Set<string>();
  const chips = readChips();
  const chip = chipRenderer(chips, chipInk());
  const used = new Set<string>();
  const ids = new Map<string, string>();
  const target = (label: string) => ids.get(label) ?? label;
  const tokenHeadings = new WeakMap<object, DocumentHeading[]>();
  const references: Record<string, string> = Object.create(null);
  let math = false;
  const md = new MarkdownIt({ html: false, linkify: true, breaks: false });
  const escape = md.utils.escapeHtml;
  // keep-all still breaks a word with Hangul before ( or after %; .word holds it, as the PDF's box does.
  // A closing . , : ; stays out, where no line starts anyway.
  const words = (text: string) =>
    text
      .split(/(\s+)/)
      .map((part) => {
        const [, word, end] = /^(.*?)([.,:;]*)$/su.exec(part)!;
        return /\p{Script=Hangul}/u.test(word) && /[^\p{L}\p{N}\p{M}]/u.test(word)
          ? `<span class="word">${escape(word)}</span>${escape(end)}`
          : escape(part);
      })
      .join("");
  md.renderer.rules.text = (tokens, i) => words(tokens[i].content);
  const reference = (id: string) => references[id] || id;
  // After the link rule, so links, images, escapes and code keep their meaning.
  md.inline.ruler.after("link", "document_chip", (state, silent) => {
    const match = /^\[([^\]\n]+)\]/.exec(state.src.slice(state.pos));
    if (!match) return false;
    if (!silent) {
      const token = state.push("document_chip", "span", 0);
      token.content = match[1];
    }
    state.pos += match[0].length;
    return true;
  });
  md.renderer.rules.document_chip = (tokens, i) => chip(tokens[i].content, escape);
  md.core.ruler.push("document_chip_quote", (state) => {
    const open: number[] = [];
    state.tokens.forEach((token, i) => {
      if (token.type === "blockquote_open") open.push(i);
      if (token.type !== "blockquote_close" || !open.length) return;
      const start = open.pop()!;
      let inline: Token | undefined;
      for (let j = i - 1; j > start && !inline; j--)
        if (state.tokens[j].type === "inline") inline = state.tokens[j];
      const last = (inline?.children || [])
        .filter(
          (c) =>
            c.type !== "softbreak" && !(c.type === "text" && !c.content.trim()),
        )
        .at(-1);
      if (last?.type !== "document_chip") return;
      state.tokens[start].attrSet("data-chip-quote", last.content);
      state.tokens[start].attrSet(
        "style",
        chipColors(chipOf(chips, last.content)),
      );
    });
  });
  md.inline.ruler.before("escape", "tex", (state, silent) => {
    const match = /^\\(?:ref\{([^}]*)\}|newpage(?:\{\})?)/.exec(
      state.src.slice(state.pos),
    );
    if (!match) return false;
    if (!silent) {
      const token = state.push("tex", "", 0);
      token.content = match[1] ?? "";
    }
    state.pos += match[0].length;
    return true;
  });
  md.renderer.rules.tex = (tokens, i) => {
    const label = tokens[i].content;
    if (!label) return "";
    // No break inside the number, as in 그림 10 or EF 3.1.3; the PDF does the same.
    return `<a href="#${escape(target(label))}">${escape(reference(label)).replaceAll(" ", "\u00a0")}</a>`;
  };
  const resolve = (href: string, image = false): string => {
    if (href.startsWith("#")) return "#" + target(href.slice(1));
    if (/^[a-z][a-z\d+.-]*:|^\/\//i.test(href))
      return !image && /^(https?:|mailto:)/i.test(href) ? href : "";
    try {
      const url = new URL(href, "https://document.invalid/" + options.path);
      const path = decodeURIComponent(url.pathname.slice(1));
      const hash =
        url.hash && path === options.path
          ? "#" + target(decodeURIComponent(url.hash.slice(1)))
          : url.hash;
      return options.resource(path, image, hash);
    } catch {
      return "";
    }
  };
  md.renderer.rules.image = (tokens, i) => {
    const token = tokens[i];
    const src = resolve(token.attrGet("src") || "", true);
    if (!src) return `<span>${escape(token.content)}</span>`;
    const width = token.attrGet("width"),
      id = token.attrGet("id"),
      size = options.imageSize?.(src);
    const img = `<img src="${escape(src)}" alt="${escape(token.content)}" loading="lazy"${size ? ` width="${size.width}" height="${size.height}"` : ""}${width ? ` style="width:${escape(width)}"` : ""}>`;
    return token.meta?.figure
      ? `<figure${id ? ` id="${escape(id)}"` : ""}>${img}<figcaption>${words(token.meta.caption)}</figcaption></figure>`
      : img;
  };
  // The caption paragraph is hidden by numberTokens and shown here instead.
  md.renderer.rules.table_open = (tokens, i, _o, _e, renderer) => {
    const table = tokens[i].meta?.table;
    if (!table) return renderer.renderToken(tokens, i, _o);
    return `<table${table.id ? ` id="${escape(table.id)}"` : ""}><caption>${words(table.caption)}</caption>\n`;
  };
  md.renderer.rules.link_open = (tokens, i, _o, _e, renderer) => {
    tokens[i].attrSet("href", resolve(tokens[i].attrGet("href") || ""));
    tokens[i].attrSet("rel", "noopener noreferrer");
    return renderer.renderToken(tokens, i, _o);
  };
  md.inline.ruler.before("escape", "math_inline", (state, silent) => {
    if (
      state.src[state.pos] !== "$" ||
      state.src[state.pos + 1] === "$" ||
      state.src[state.pos - 1] === "$"
    )
      return false;
    const end = state.src.indexOf("$", state.pos + 1);
    if (end <= state.pos + 1 || state.src.slice(state.pos, end).includes("\n"))
      return false;
    if (!silent) {
      const token = state.push("math_inline", "", 0);
      token.content = state.src.slice(state.pos + 1, end);
    }
    state.pos = end + 1;
    return true;
  });
  md.renderer.rules.math_inline = (tokens, i) => {
    math = true;
    return katex.renderToString(tokens[i].content, {
      trust: false,
      throwOnError: false,
      strict: "ignore",
      maxExpand: 1000,
    });
  };
  md.block.ruler.before(
    "fence",
    "math_block",
    (state, start, end, silent) => {
      const line = state.src
        .slice(state.bMarks[start] + state.tShift[start], state.eMarks[start])
        .trim();
      if (!line.startsWith("$$")) return false;
      let last = start,
        value = line.slice(2);
      if (value.endsWith("$$")) value = value.slice(0, -2);
      else {
        const parts = [value];
        for (last = start + 1; last < end; last++) {
          const next = state.src.slice(
            state.bMarks[last] + state.tShift[last],
            state.eMarks[last],
          );
          if (next.trim() === "$$") break;
          parts.push(next);
        }
        if (last === end) return false;
        value = parts.join("\n");
      }
      if (!silent) {
        const token = state.push("math_block", "", 0);
        token.content = value;
        token.block = true;
        token.map = [start, last + 1];
      }
      state.line = last + 1;
      return true;
    },
  );
  md.renderer.rules.math_block = (tokens, i) => {
    math = true;
    return katex.renderToString(tokens[i].content, {
      displayMode: true,
      trust: false,
      throwOnError: false,
      strict: "ignore",
      maxExpand: 1000,
    });
  };
  const body = documentBody(source);
  const tokens = md.parse(body, {});
  // Other LaTeX stays as text on the web.
  for (const token of tokens)
    for (const child of token.children || [])
      for (const m of child.type === "text"
        ? child.content.matchAll(/\\[A-Za-z]+/g)
        : [])
        warnings.add(`LaTeX 명령 ${m[0]}: 웹 문서에서 쓸 수 없어 글자 그대로 나옵니다`);
  Object.assign(references, numberTokens(tokens, settings).references);
  const visible = tokens;
  for (let i = 0; i < visible.length; i++) {
    const token = visible[i];
    if (token.type === "heading_open") {
      const inline = visible[i + 1];
      const label = /\s*\{#([\w:.-]+)\}\s*$/.exec(inline.content)?.[1];
      const original = inline.content.replace(/\s*\{#[\w:.-]+\}\s*$/, "");
      const text = token.meta.numbering.title;
      const slug =
        original
          .toLowerCase()
          .replace(/[^\p{L}\p{N}]+/gu, "-")
          .replace(/^-|-$/g, "") || "section";
      const numbering = token.meta.numbering;
      const base =
        (numbering.label && options.numberId?.(numbering.reference)) ||
        label ||
        slug;
      let id = base,
        suffix = 1;
      while (used.has(id)) id = base + "-" + ++suffix;
      used.add(id);
      if (label) ids.set(label, id);
      token.attrSet("id", id);
      inline.content = text;
      inline.children = md.parseInline(text, {})[0].children;
      tokenHeadings.set(token, [
        { id, text, level: Number(token.tag.slice(1)) },
      ]);
    }
  }
  const html = md.renderer.render(visible, md.options, {});
  const collectHeadings = (tokens: Token[]): DocumentHeading[] =>
    tokens.flatMap((t) => [
      ...(tokenHeadings.get(t) || []),
      ...collectHeadings(t.children || []),
    ]);
  headings.push(...collectHeadings(visible));
  // Project headings join the outline without changing Markdown chapter boundaries.
  const level = (t: Token) => Number(t.tag.slice(1));
  const chapterLevel = Math.max(
    Math.min(...visible.filter((t) => t.type === "heading_open").map(level)),
    options.splitLevel ?? 0,
  );
  const starts = visible.flatMap((token, i) =>
    token.type === "heading_open" && level(token) <= chapterLevel ? [i] : [],
  );
  // A group with text is a page; a bare one leads its first page, or is one if none follows.
  type Page = {
    id: string;
    title: string;
    headings: DocumentHeading[];
    html: string;
    groups: { id: string; title: string }[];
    group: boolean;
  };
  const pages: Page[] = [];
  const page = (
    id: string,
    title: string,
    tokens: Token[],
    groups: Page["groups"],
    group: boolean,
  ) =>
    pages.push({
      id,
      title,
      headings: collectHeadings(tokens),
      html: md.renderer.render(tokens, md.options, {}),
      groups,
      group,
    });
  const trail: { id: string; title: string; level: number }[] = [];
  let bare: {
    tokens: Token[];
    level: number;
    id: string;
    title: string;
    groups: Page["groups"];
  }[] = [];
  const standalone = () => {
    const last = bare.at(-1)!;
    page(
      last.id,
      last.title,
      bare.flatMap((b) => b.tokens),
      last.groups,
      true,
    );
    bare = [];
  };
  starts.forEach((start, i) => {
    const end = starts[i + 1] ?? visible.length;
    const heading = visible[start],
      depth = level(heading),
      id = heading.attrGet("id")!,
      segment = visible.slice(start, end),
      title = collectHeadings(segment)[0].text;
    if (bare.length && bare.at(-1)!.level >= depth) standalone();
    while (trail.length && trail.at(-1)!.level >= depth) trail.pop();
    const groups = trail.map((g) => ({ id: g.id, title: g.title }));
    const group = depth < chapterLevel;
    if (group) {
      trail.push({ id, title, level: depth });
      // heading_open, inline, heading_close and nothing else
      if (segment.length === 3) {
        bare.push({ tokens: segment, level: depth, id, title, groups });
        return;
      }
    }
    page(
      id,
      title,
      [...bare.flatMap((b) => b.tokens), ...segment],
      groups,
      group,
    );
    bare = [];
  });
  if (bare.length) standalone();
  return {
    html,
    source,
    headings,
    pages,
    introduction: md.renderer.render(
      visible.slice(0, starts[0] ?? visible.length),
      md.options,
      {},
    ),
    warnings: [...warnings],
    math,
  };
}
