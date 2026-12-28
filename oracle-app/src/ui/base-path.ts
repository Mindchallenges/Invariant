/** Where the app stands on its origin: at its front (ADR-045 I27C). */
export const BASE_PATH = "";

/**
 * Today's page, as the engine calls the one from before the app, for what the app has no screen
 * for. It has one address, whatever it is to show there: the web agent's `frontdoor.OLD_PAGE`.
 */
export const TODAY = "/old";
