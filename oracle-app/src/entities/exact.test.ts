import { expect, it } from "vitest";
import { piecesOf } from "./exact";

const words = (line: string) => piecesOf(line).filter(({ isWord }) => isWord).map(({ text }) => text);

it("keeps every mark with its word, so that a line breaks at its spaces alone", () => {
  expect(words("python -m billing.export invoices --month 2026-11 --to=exports/ a/b|c;d&&e")).toEqual(["python", "-m", "billing.export", "invoices", "--month", "2026-11", "--to=exports/", "a/b|c;d&&e"]);
  expect(words("npm run export:*")).toEqual(["npm", "run", "export:*"]);
  expect(words("a\u00adb c\u200bd e?f")).toEqual(["a\u00adb", "c\u200bd", "e?f"]);
  expect(words(" \n\t")).toEqual([]);
});

it.each(["", " ", "one", "  two  spaces\n\ttab ", "--month", "a-b -c", "שלום --x", `${"w".repeat(9000)}-x`])("leaves the text exactly as it is: %j", (line) => {
  expect(piecesOf(line).map(({ text }) => text).join("")).toBe(line);
});
