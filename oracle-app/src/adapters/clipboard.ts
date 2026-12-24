/**
 * Puts a text on the clipboard. False where that cannot be: a page without HTTPS
 * has no clipboard, and a browser may refuse one.
 */
export async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
