import { definePlugin } from "../../sdk";
import { BudgetScreen } from "./ui/BudgetScreen";
import { ProjectScreen } from "./ui/ProjectScreen";
import { QueuesScreen } from "./ui/QueuesScreen";
import { SuggestionsScreen } from "./ui/SuggestionsScreen";
import { WORDS } from "./ui/words";

/** Every project as a line, one project down the page, a stop's sheet over both, what is suggested in one, and the week's budget. */
export default definePlugin({
  id: "oracle-queues",
  tabs: [{ title: WORDS.tab, screen: "" }],
  screens: [
    { path: "", title: WORDS.tab, View: QueuesScreen },
    { path: "project", title: WORDS.title, tab: "", View: ProjectScreen },
    { path: "suggestions", title: WORDS.suggestion.title, tab: "", View: SuggestionsScreen },
    { path: "budget", title: WORDS.budget.title, tab: "", View: BudgetScreen },
  ],
});
