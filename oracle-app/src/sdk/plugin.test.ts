import { expect, it } from "vitest";
import { SDK_VERSION, definePlugin } from ".";

const View = () => null;

it("leaves every slot a plug-in does not fill empty", () => {
  expect(definePlugin({ id: "oracle-notes" })).toEqual({
    id: "oracle-notes",
    tabs: [],
    screens: [],
    documentBlocks: [],
    projectSheets: [],
  });
});

it("refuses a tab that opens no screen of the plug-in", () => {
  const screens = [{ path: "notes", title: "Notes", View }];
  const open = (screen: string) => definePlugin({ id: "oracle-notes", tabs: [{ title: "Notes", screen }], screens });
  expect(open("notes").tabs).toHaveLength(1);
  expect(() => open("note")).toThrow('the tab "Notes" opens no screen');
});

it("refuses a screen that does not say which tab it belongs to", () => {
  const open = (tab: { tab?: string | null }) =>
    definePlugin({ id: "oracle-notes", screens: [{ path: "note", title: "A note", View, ...tab }] });
  expect(() => open({})).toThrow('the screen "note" does not say which tab it belongs to');
  expect(open({ tab: null }).screens).toHaveLength(1);
  expect(open({ tab: "documents" }).screens).toHaveLength(1);
});

it("has a version of its own", () => {
  expect(SDK_VERSION).toBe("0.10.0");
});
