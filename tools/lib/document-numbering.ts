import MarkdownIt from "markdown-it";
import type Token from "markdown-it/lib/token.mjs";
import {
  defaultNumbering,
  numberingSchema,
  headingCounter,
  formatNumber,
  fillPattern,
  listReference,
  type Numbering,
} from "./numbering.ts";

type Caption = {
  id?: string;
  label: string;
  caption: string;
  reference: string;
};
// A "Table:", "table:" or ":" paragraph next to a table, with an optional {#tbl-…}.
const tableCaption =
  /^(?:[Tt]able)?:[ \t]+([\s\S]*?)[ \t]*(?:\{([^{}\n]*)\})?[ \t]*$/;

function captioned(
  spec: Numbering["figures"],
  number: number,
  text: string,
  id?: string,
): Caption {
  const label = spec.enabled ? formatNumber([number], [spec.label]) : "";
  const values = { label, caption: text };
  const caption = spec.enabled ? fillPattern(spec.caption, values) : text;
  const reference = spec.enabled
    ? fillPattern(
        formatNumber([number], [spec.label], {
          ...spec.label,
          style: spec.label.referenceStyle,
          format: spec.label.reference,
        }),
        values,
      )
    : text;
  return { id, label, caption, reference };
}

export const documentBody = (source: string) =>
  source.replace(/^---\r?\n[\s\S]*?\r?\n(?:---|\.\.\.)\s*(?:\r?\n|$)/, "");

/** Resolve counters and references once, before either HTML or Typst rendering. */
export function numberTokens(tokens: Token[], value?: Numbering) {
  const settings = numberingSchema.parse(value || defaultNumbering());
  const nextHeading = headingCounter(settings);
  const headings: ReturnType<typeof nextHeading>[] = [];
  const references: Record<string, string> = Object.create(null);
  const figures: Caption[] = [];
  const tables: Caption[] = [];
  const captions = new Set<Token>();
  // The caption paragraph at k, when it is a sibling of the table at `level`.
  const captionAt = (k: number, level: number) => {
    const inline = tokens[k + 1];
    if (
      tokens[k]?.type !== "paragraph_open" ||
      tokens[k].level !== level ||
      inline?.type !== "inline" ||
      tokens[k + 2]?.type !== "paragraph_close" ||
      captions.has(inline)
    )
      return null;
    const match = tableCaption.exec(inline.content);
    return match ? { k, inline, match } : null;
  };
  const lists: { ordered: boolean; next: number }[] = [];
  let headingLabels = Array(6).fill("") as string[];
  for (let i = 0; i < tokens.length; i++) {
    const token = tokens[i];
    if (token.type === "heading_open") {
      const inline = tokens[i + 1];
      const id = /\s*\{#([\w:.-]+)\}\s*$/.exec(inline.content)?.[1];
      const title = inline.content
        .replace(/\s*\{#[\w:.-]+\}\s*$/, "")
        .replaceAll("\\textquoteright{}", "’");
      const info = nextHeading(title, Number(token.tag.slice(1)));
      headings.push(info);
      headingLabels = info.labels;
      token.meta = { ...token.meta, numbering: info };
      if (id) references[id] = info.reference;
    }
    if (token.type === "table_open") {
      let close = i + 1;
      while (close < tokens.length && tokens[close].type !== "table_close")
        close++;
      const found =
        captionAt(close + 1, token.level) ?? captionAt(i - 3, token.level);
      if (found) {
        captions.add(found.inline);
        const id = /#([\w:.-]+)/.exec(found.match[2] || "")?.[1];
        const entry = captioned(
          settings.tables,
          tables.length + 1,
          found.match[1].trim(),
          id,
        );
        tables.push(entry);
        token.meta = { ...token.meta, table: entry };
        if (id) references[id] = entry.reference;
        // The caption shows with the table, not as a paragraph of its own.
        tokens[found.k].hidden = tokens[found.k + 2].hidden = true;
        found.inline.children = [];
      }
    }
    if (token.type === "ordered_list_open" || token.type === "bullet_list_open")
      lists.push({
        ordered: token.type === "ordered_list_open",
        next: Number(token.attrGet("start") || 1),
      });
    if (token.type === "list_item_open") {
      const list = lists.at(-1)!;
      if (list.ordered && settings.lists.enabled) {
        const numbers = lists
          .filter((l) => l.ordered)
          .map((l) => (l === list ? l.next : l.next - 1));
        token.attrSet(
          "data-marker",
          formatNumber(numbers, settings.lists.levels),
        );
      } else if (!list.ordered && settings.bullets.enabled) {
        const depth = lists.filter((l) => !l.ordered).length;
        token.attrSet(
          "data-marker",
          settings.bullets.symbols[
            Math.min(depth - 1, settings.bullets.symbols.length - 1)
          ],
        );
      }
      list.next++;
    }
    if (token.type === "inline") {
      for (const match of token.content.matchAll(/\\label\{([\w:.-]+)\}/g)) {
        const numbers = lists.filter((l) => l.ordered).map((l) => l.next - 1);
        references[match[1]] =
          numbers.length && settings.lists.enabled
            ? listReference(numbers, settings, headingLabels)
            : numbers.join(".") || match[1];
      }
      const children = token.children || [];
      for (let j = 0; j < children.length; j++) {
        const image = children[j];
        if (image.type !== "image") continue;
        const attrs =
          children[j + 1]?.type === "text"
            ? /^\{([^}]*)\}/.exec(children[j + 1].content)
            : null;
        if (attrs) {
          const id = /#([\w:.-]+)/.exec(attrs[1])?.[1];
          const width =
            /width=(?:"([\d.]+(?:%|px|cm|mm))"|([\d.]+(?:%|px|cm|mm)))/.exec(
              attrs[1],
            );
          if (id) image.attrSet("id", id);
          if (width) image.attrSet("width", width[1] || width[2]);
          children[j + 1].content = children[j + 1].content.slice(
            attrs[0].length,
          );
        }
        if (
          !children.every(
            (c) => c === image || (c.type === "text" && !c.content.trim()),
          )
        )
          continue;
        const entry = captioned(
          settings.figures,
          figures.length + 1,
          image.content,
          image.attrGet("id") || undefined,
        );
        figures.push(entry);
        image.meta = {
          ...image.meta,
          figure: true,
          caption: entry.caption,
          label: entry.label,
        };
        if (entry.id) references[entry.id] = entry.reference;
        if (tokens[i - 1]?.type === "paragraph_open")
          tokens[i - 1].hidden = true;
        if (tokens[i + 1]?.type === "paragraph_close")
          tokens[i + 1].hidden = true;
      }
    }
    if (
      token.type === "ordered_list_close" ||
      token.type === "bullet_list_close"
    )
      lists.pop();
  }
  return { settings, headings, figures, tables, references };
}

export function numberDocument(source: string, settings?: Numbering) {
  return numberTokens(
    new MarkdownIt().parse(documentBody(source), {}),
    settings,
  );
}
