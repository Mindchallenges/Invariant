import { definePlugin } from "../../sdk";
import { InspectionsScreen } from "./ui/InspectionsScreen";
import { LandingScreen } from "./ui/LandingScreen";
import { WORDS } from "./ui/words";

/** No tab of its own: the inspections are opened from their count under the lines, and one landing from there or from its stop. */
export default definePlugin({
  id: "oracle-reviews",
  screens: [
    { path: "inspections", title: WORDS.title, tab: "", View: InspectionsScreen },
    { path: "landing", title: WORDS.one, tab: "", View: LandingScreen },
  ],
});
