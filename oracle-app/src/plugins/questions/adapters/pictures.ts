import { type PageLook, lookOfPage } from "../../../sdk/adapters";
import type { Mark, Marks } from "../entities/marks";
import type { Picture, Pictures } from "../use-cases/ports";

/** The most of a picture's long side, in pixels (ADR-045 I10). */
const LONG_SIDE = 2048;
const JPEG = "image/jpeg";
const PHOTO_QUALITY = 0.85;
const DRAWN_QUALITY = 0.92;

/** In parts of the picture's long side. */
const PEN = 1 / 110;
const LETTERS = 1 / 20;
/** The dark edge beside the pen, in parts of the pen: it is seen on any picture. */
const EDGE = 0.45;
/** The most of the width that words take; longer ones become smaller. */
const WORDS_WIDTH = 0.94;

/** What `read` gives out: a canvas is the only form a picture has here,
 * because the page's policy lets none be shown from memory by address. */
interface OnCanvas extends Picture {
  readonly canvas: HTMLCanvasElement;
}

function canvasOf(width: number, height: number) {
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = [width, height];
  return { canvas, pen: canvas.getContext("2d") };
}

/** A new picture from a file: upright, small enough, and nothing but its colours. */
async function drawnAnew(file: Blob): Promise<OnCanvas | null> {
  try {
    const old = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, LONG_SIDE / Math.max(old.width, old.height));
    const [width, height] = [old.width, old.height].map((side) => Math.max(1, Math.round(side * scale)));
    const { canvas, pen } = canvasOf(width ?? 1, height ?? 1);
    if (pen === null) return null;
    // A JPEG knows nothing seen through; unpainted that would be black.
    pen.fillStyle = "white";
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(old, 0, 0, canvas.width, canvas.height);
    old.close();
    return { canvas, width: canvas.width, height: canvas.height };
  } catch {
    return null;
  }
}

function drawMark(pen: CanvasRenderingContext2D, mark: Mark, { width, height }: Picture, look: PageLook): void {
  // The main button's two: the same in the dark and in the light, as the picture
  // that is sent must be.
  const [colour, edge] = [look.colour("main"), look.colour("main-ink")];
  const long = Math.max(width, height);
  const thick = long * PEN;
  pen.lineCap = pen.lineJoin = "round";
  if (mark.kind === "line") {
    pen.beginPath();
    mark.points.forEach(([x, y], n) => (n === 0 ? pen.moveTo(x * width, y * height) : pen.lineTo(x * width, y * height)));
    const [first] = mark.points;
    // A line of no length is not drawn at all, and a tap is meant as a dot.
    if (mark.points.length === 1 && first) pen.lineTo(first[0] * width + 0.1, first[1] * height);
    [pen.strokeStyle, pen.lineWidth] = [edge, thick * (1 + 2 * EDGE)];
    pen.stroke();
    [pen.strokeStyle, pen.lineWidth] = [colour, thick];
    pen.stroke();
    return;
  }
  const letters = (size: number) => `700 ${size}px ${look.family}`;
  pen.font = letters(long * LETTERS);
  const wide = pen.measureText(mark.text).width;
  const room = width * WORDS_WIDTH;
  if (wide > room) pen.font = letters((long * LETTERS * room) / wide);
  [pen.textAlign, pen.textBaseline] = ["center", "middle"];
  // Whole on the picture, wherever their middle was put.
  const half = Math.min(wide, room) / 2;
  const x = Math.min(width - half, Math.max(half, mark.at[0] * width));
  const y = Math.min(height - thick * 3, Math.max(thick * 3, mark.at[1] * height));
  [pen.strokeStyle, pen.lineWidth] = [edge, thick];
  pen.strokeText(mark.text, x, y);
  pen.fillStyle = colour;
  pen.fillText(mark.text, x, y);
}

/** Draws a picture with its marks onto a canvas on the page, or onto the one that is sent. */
export function paint(picture: Picture, marks: Marks, onto: HTMLCanvasElement): void {
  if (onto.width !== picture.width) onto.width = picture.width;
  if (onto.height !== picture.height) onto.height = picture.height;
  const pen = onto.getContext("2d");
  if (pen === null) return;
  pen.drawImage((picture as OnCanvas).canvas, 0, 0);
  const look = lookOfPage();
  for (const mark of marks) drawMark(pen, mark, picture, look);
}

const fileOf = (canvas: HTMLCanvasElement, type: string, quality?: number) =>
  new Promise<Blob | null>((done) => canvas.toBlob(done, type, quality));

export const browserPictures: Pictures = {
  read: drawnAnew,
  async bytes(picture, marks) {
    const { canvas } = canvasOf(picture.width, picture.height);
    paint(picture, marks, canvas);
    if (marks.length === 0) return fileOf(canvas, JPEG, PHOTO_QUALITY);
    const both = await Promise.all([fileOf(canvas, "image/png"), fileOf(canvas, JPEG, DRAWN_QUALITY)]);
    return both.reduce((one, other) => (one !== null && (other === null || one.size <= other.size) ? one : other));
  },
};
