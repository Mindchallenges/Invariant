import type { Cancel } from "../use-cases/ports";

/** The page's look, as values: a canvas and a frame read no style sheet of ours. */
export interface PageLook {
  readonly dark: boolean;
  readonly family: string;
  /** A colour of the tokens, by its name there. */
  colour(name: string): string;
  /** A size of the tokens, by its name there, in pixels. */
  pixels(name: string): number;
}

/** Where a page has no style sheet, as in a test: something that can be seen. */
const NONE = { colour: "#808080", family: "sans-serif", pixels: 16 };

const palette = () => window.matchMedia("(prefers-color-scheme: dark)");

export function lookOfPage(): PageLook {
  const style = getComputedStyle(document.documentElement);
  const read = (name: string) => style.getPropertyValue(`--${name}`).trim();
  return {
    dark: palette().matches,
    family: read("font-sans") || NONE.family,
    colour: (name) => read(`color-${name}`) || NONE.colour,
    pixels: (name) => parseFloat(read(name)) || NONE.pixels,
  };
}

/** Calls back when the device changes between light and dark. */
export function onNewLook(changed: () => void): Cancel {
  const device = palette();
  device.addEventListener("change", changed);
  return () => device.removeEventListener("change", changed);
}
