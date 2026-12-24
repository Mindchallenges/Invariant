/** What a page's address says: which document, where on it, and whose draft. */
export interface Where {
  readonly project: string;
  /** Null where only a need is known: the Mac knows the page it is on. */
  readonly page: string | null;
  /** The need whose drawing is wanted, which is a place too. */
  readonly need: string | null;
  readonly place: string | null;
  /** The task whose draft is read; null for what has landed. */
  readonly draft: string | null;
}

/** Null for an address that names no document. */
export function whereOf(query: Readonly<Record<string, string>>): Where | null {
  const { project, page = null, need = null, place = null, draft = null } = query;
  if (!project || (!page && !need)) return null;
  return { project, page: page || null, need: need || null, place: place || null, draft: draft || null };
}

/** As a query again, with nothing in it that says nothing. */
export function queryOf(where: Where): Record<string, string> {
  return Object.fromEntries(
    Object.entries(where).filter((entry): entry is [string, string] => entry[1] !== null),
  );
}

/** Where a link inside a document leads: the same project and the same draft. */
export function beside(where: Where, page: string, place: string | null, need: string | null = null): Where {
  return { ...where, page, place, need };
}

/** Whether both are read from the same text, so that moving between them loads nothing new. */
export function isSameText(one: Where, other: Where): boolean {
  return one.project === other.project && one.page === other.page && one.draft === other.draft;
}

/** A name for a text, to keep something by. */
export function nameOf({ project, page, draft }: Pick<Where, "project" | "page" | "draft">): string {
  return JSON.stringify([project, page, draft]);
}
