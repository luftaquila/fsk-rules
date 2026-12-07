// Label ink from glyph outlines: font metrics alone do not centre "EF" or "모노코크".
import { readFileSync } from "node:fs";

export type FontInk = {
  /** Ascent and descent of the font's lines, and its capitals' height, in em. */
  ascent: number;
  descent: number;
  capHeight: number;
  /** How far to move a label right (em) to centre its ink in its width. */
  inkShift(label: string): number;
  /** How high the middle of a label's ink is above its baseline (em). */
  inkMiddle(label: string): number;
};

/** Reads the font file (a TrueType font with a format 12 cmap). */
export function readFontInk(file: string): FontInk {
  const data = readFileSync(file);
  const tables = new Map<string, number>();
  for (let i = 0, n = data.readUInt16BE(4); i < n; i++) {
    const record = 12 + i * 16;
    tables.set(data.toString("latin1", record, record + 4), data.readUInt32BE(record + 8));
  }
  const table = (tag: string) => {
    const offset = tables.get(tag);
    if (offset === undefined) throw new Error(`${file}: ${tag} 표가 없습니다`);
    return offset;
  };
  const head = table("head"), hhea = table("hhea"), hmtx = table("hmtx"), os2 = table("OS/2");
  const loca = table("loca"), glyf = table("glyf"), cmap = table("cmap");
  const unitsPerEm = data.readUInt16BE(head + 18);
  const longLoca = data.readInt16BE(head + 50) === 1;
  const metrics = data.readUInt16BE(hhea + 34);

  let groups = -1;
  for (let i = 0, n = data.readUInt16BE(cmap + 2); i < n; i++) {
    const record = cmap + 4 + i * 8;
    const subtable = cmap + data.readUInt32BE(record + 4);
    if (data.readUInt16BE(record) === 3 && data.readUInt16BE(record + 2) === 10 && data.readUInt16BE(subtable) === 12)
      groups = subtable;
  }
  if (groups < 0) throw new Error(`${file}: 유니코드 cmap(형식 12)이 없습니다`);
  const glyphOf = (code: number) => {
    for (let i = 0, n = data.readUInt32BE(groups + 12); i < n; i++) {
      const group = groups + 16 + i * 12;
      const first = data.readUInt32BE(group);
      if (code >= first && code <= data.readUInt32BE(group + 4))
        return data.readUInt32BE(group + 8) + code - first;
    }
    throw new Error(`${file}: '${String.fromCodePoint(code)}' 글자가 글꼴에 없습니다`);
  };
  const advance = (glyph: number) => data.readUInt16BE(hmtx + Math.min(glyph, metrics - 1) * 4);
  const location = (glyph: number) =>
    longLoca ? data.readUInt32BE(loca + glyph * 4) : data.readUInt16BE(loca + glyph * 2) * 2;
  // The outline's bounds [xMin, yMin, xMax, yMax], none for a blank glyph.
  const bounds = (glyph: number) => {
    const start = location(glyph);
    if (location(glyph + 1) === start) return undefined;
    return [2, 4, 6, 8].map((k) => data.readInt16BE(glyf + start + k));
  };

  // Without kerning: it moves only inner glyphs, so the ink's offset from the middle stays.
  const ink = (label: string) => {
    let pen = 0, left = Infinity, right = -Infinity, low = Infinity, high = -Infinity;
    for (const char of label) {
      const glyph = glyphOf(char.codePointAt(0)!);
      const box = bounds(glyph);
      if (box) {
        left = Math.min(left, pen + box[0]);
        right = Math.max(right, pen + box[2]);
        low = Math.min(low, box[1]);
        high = Math.max(high, box[3]);
      }
      pen += advance(glyph);
    }
    if (left === Infinity) throw new Error(`칩 글자 '${label}'에 보이는 글자가 없습니다`);
    return { width: pen, left, right, low, high };
  };
  return {
    ascent: data.readInt16BE(hhea + 4) / unitsPerEm,
    descent: -data.readInt16BE(hhea + 6) / unitsPerEm,
    capHeight: data.readInt16BE(os2 + 88) / unitsPerEm,
    inkShift(label) {
      const { width, left, right } = ink(label);
      return (width - left - right) / 2 / unitsPerEm;
    },
    inkMiddle(label) {
      const { low, high } = ink(label);
      return (low + high) / 2 / unitsPerEm;
    },
  };
}
