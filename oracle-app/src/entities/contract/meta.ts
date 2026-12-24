/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/meta.schema.json dc5de967baac2a9ba5677516fd24ed763e28b74a7a859f8a6027118a093051c9
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../route";

/**
 * What the app needs to know about the server before it draws anything.
 *
 * ``signing`` and ``push`` say whether each is offered to this page now. ``warning`` is the sentence to show while the page is served without HTTPS, else null. ``plugins`` are the features built into the app, by id, and ``engine`` is invariant's own version.
 */
export type Meta = {
  readonly engine: string;
  readonly plugins: ReadonlyArray<string>;
  readonly push: boolean;
  readonly signing: boolean;
  readonly warning: string | null;
};

export const getMeta: Route<null, Meta> = { method: "GET", path: "/api/v1/meta" };
