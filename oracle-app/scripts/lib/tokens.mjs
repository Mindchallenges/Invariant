// The design's tokens as custom properties. The one place a colour, a size or a
// font reaches the app: its style sheets name these and write none of their own.

/**
 * From here on the page is laid out as on a Mac. The tokens name the two
 * layouts and not where one ends: a tablet held upright is still a phone.
 */
const MAC_FROM = "900px";

/**
 * How a sheet stands in each layout, in the tokens' own terms ("Tokens of the
 * line map", Sheets). It is here because only this file knows the two layouts.
 */
const SHEET = {
  "sheet-place": { phone: "auto 0 0", mac: "0 0 0 auto" },
  "sheet-span": { phone: "100%", mac: "var(--sheet-width)" },
  "sheet-height": { phone: "fit-content", mac: "100%" },
  "sheet-height-most": { phone: "var(--sheet-height-max)", mac: "100%" },
  "sheet-corners": { phone: "var(--radius-sheet) var(--radius-sheet) 0 0", mac: "0" },
  // In the light palette a sheet and the page are both white: with no veil
  // between them, a line says where the panel starts.
  "sheet-edge": { phone: "0", mac: "thin solid var(--color-rule)" },
  "sheet-veil": {
    phone: "color-mix(in srgb, var(--color-main-ink) 60%, transparent)",
    mac: "transparent",
  },
};

/**
 * The ground of what stands on a sheet: a cross, a box of facts, a bubble. In the
 * light palette a sheet is as white as the page, so the page's own would not show.
 */
const INSET = { light: "var(--color-panel)", dark: "var(--color-bg)" };

/**
 * Overpass keeps more room above its capitals than below its line, so a label
 * stands too high in every button and tab. These two put the middle of the
 * capitals in the middle of the line and leave the line as high as it was.
 * Measured on the shipped file, in parts of 2000: ascent 1766, descent 766,
 * capitals 1400. A test holds them to that file.
 */
const LINE = 1766 + 766;
const CAPITALS = 1400;
const shareOf = (part) => `${(part / 20).toFixed(1)}%`;
const FONT_FIT =
  `  ascent-override: ${shareOf((LINE + CAPITALS) / 2)};\n` +
  `  descent-override: ${shareOf((LINE - CAPITALS) / 2)};\n  line-gap-override: 0%;\n`;

const line = ([name, value]) => `  --${name}: ${value};\n`;
const rootOf = (entries, indent = "", first = "") =>
  `${indent}:root {\n${first}${entries.map((entry) => indent + line(entry)).join("")}${indent}}\n`;

/** A token's value in one layout; one written once is the same in both. */
const inLayout = (value, layout) => (typeof value === "object" ? value[layout] : value);

/** Every token that is no colour, as name and value; `{phone, mac}` stays as it is. */
function figuresOf({ type, spacing, radius, size }) {
  const figures = [["font-sans", type.families.sans]];
  for (const weight of type.weights) figures.push([`weight-${weight}`, String(weight)]);
  for (const { name, fontSize, lineHeight, fontWeight } of type.styles) {
    if (typeof fontSize === "object" && "least" in fontSize) {
      figures.push([`type-${name}-least`, fontSize.least], [`type-${name}-most`, fontSize.most]);
    } else figures.push([`type-${name}`, fontSize]);
    if (lineHeight !== undefined) figures.push([`type-${name}-line`, lineHeight]);
    if (fontWeight !== undefined) figures.push([`type-${name}-weight`, String(fontWeight)]);
  }
  for (const { tokens } of [spacing, radius, size]) {
    for (const { name, value } of tokens) figures.push([name, value]);
  }
  return [...figures, ...Object.entries(SHEET)];
}

/** The style sheet: the typeface, both palettes, both layouts. */
export function styleSheetOf(tokens, fontFile) {
  const colours = (theme) =>
    [...tokens.color.tokens.map(({ name, value }) => [`color-${name}`, value[theme]]), ["sheet-inset", INSET[theme]]];
  const figures = figuresOf(tokens);
  const phone = figures.map(([name, value]) => [name, inLayout(value, "phone")]);
  const mac = figures
    .filter(([, value]) => typeof value === "object")
    .map(([name, value]) => [name, value.mac]);
  return [
    `@font-face {\n  font-family: "Overpass";\n  src: url("./${fontFile}") format("woff2");\n` +
      FONT_FIT +
      "  font-weight: 100 900;\n  font-display: swap;\n}\n",
    rootOf([...colours("light"), ...phone], "", "  color-scheme: light dark;\n"),
    `@media (prefers-color-scheme: dark) {\n${rootOf(colours("dark"), "  ")}}\n`,
    `@media (min-width: ${MAC_FROM}) {\n${rootOf(mac, "  ")}}\n`,
  ].join("\n");
}

/** What is needed as a value: the names of the colours, and that of the browser's own bars. */
export function lookModuleOf(tokens) {
  const ground = tokens.color.tokens.find(({ name }) => name === "bg").value;
  const names = tokens.color.tokens.map(({ name }) => name);
  return `/** Every colour there is, for what cannot read a style sheet: a drawing. */
export const COLOURS = ${JSON.stringify(names)} as const;
export const THEME_COLOR = ${JSON.stringify({ light: ground.light, dark: ground.dark })} as const;\n`;
}
