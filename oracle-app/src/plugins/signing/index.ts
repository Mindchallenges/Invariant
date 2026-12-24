import { definePlugin } from "../../sdk";
import { SignersScreen } from "./ui/SignersScreen";
import { SignoffScreen } from "./ui/SignoffScreen";
import { WORDS } from "./ui/words";

/** No tab of its own: a sign-off is opened from its card or its notice, and who can sign from the settings. */
export default definePlugin({
  id: "oracle-signing",
  screens: [
    { path: "signoff", title: WORDS.signoff, tab: "", View: SignoffScreen },
    { path: "signers", title: WORDS.signers.title, tab: "settings", View: SignersScreen },
  ],
});
