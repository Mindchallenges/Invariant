import { expect, it, vi } from "vitest";
import { browserFront, browserSteps } from "./browser";

it("notes in a step of the history how far down it was, and nothing in the next", () => {
  history.replaceState({ router: 1 }, "");
  expect(browserSteps.kept()).toBeNull();
  browserSteps.keep(640);
  expect(history.state).toMatchObject({ router: 1 });
  expect(browserSteps.kept()).toBe(640);
  history.pushState(null, "");
  expect(browserSteps.kept()).toBeNull();
});

it("knows whether the page is in front", () => {
  expect(browserFront.is()).toBe(true);
  vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
  expect(browserFront.is()).toBe(false);
});
