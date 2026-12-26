/**
 * What the reader has marked in the section of this heading, or nothing. A section
 * reaches from its heading to the next one that notes can stand at.
 */
export function chosenAt(titled: HTMLElement): string {
  const chosen = document.getSelection();
  const text = titled.closest("article");
  if (chosen === null || chosen.isCollapsed || chosen.rangeCount === 0 || text === null) return "";
  const from = chosen.getRangeAt(0).startContainer;
  if (!text.contains(from)) return "";
  const begins = (one: Element) =>
    one.contains(from) || (one.compareDocumentPosition(from) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;
  return [...text.querySelectorAll("[data-notes]")].findLast(begins) === titled ? chosen.toString().trim() : "";
}
