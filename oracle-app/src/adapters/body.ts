/** The most bytes of a body, where its route says nothing else (ADR-008 D14). */
const USUAL = 4096;

/** Whether a body is more than its route takes, as it would travel. */
export function isTooLong(body: unknown, most: number = USUAL): boolean {
  const size = body instanceof Blob ? body.size : new TextEncoder().encode(JSON.stringify(body)).length;
  return size > most;
}
