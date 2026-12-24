import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";

// jsdom draws no dialogs. What a sheet needs of one is whether it is open.
beforeEach(() => {
  // A test may ask for Node alone, without a page.
  if (typeof HTMLDialogElement === "undefined") return;
  HTMLDialogElement.prototype.showModal = function showModal() {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function close() {
    this.open = false;
  };
});

afterEach(cleanup);
