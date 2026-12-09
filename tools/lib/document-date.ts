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

// The front matter date as the PDF and the web show it: today or YYYY-MM-DD is formatted, other text stays.
export function documentDate(value: unknown, style: unknown): unknown {
  let date = value;
  if (typeof date === "string" && ["today", "now", "last-modified"].includes(date.trim()))
    date = new Date(new Date().toISOString().slice(0, 10));
  if (typeof date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(date.trim())) date = new Date(date.trim());
  if (!(date instanceof Date)) return value;
  if (typeof style === "string" && ["full", "long", "medium", "short"].includes(style)) return formatDate(date, style);
  if (style) console.warn(`WARNING: date-format ${style} is not supported; the date is written as ${date.toISOString().slice(0, 10)}`);
  return date.toISOString().slice(0, 10);
}
