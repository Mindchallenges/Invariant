import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { placesOf } from "../scripts/lib/places.mjs";
import { faultsOf, moduleOf, nameOfRoute, typeOf } from "../scripts/lib/schema.mjs";
import recorded from "./recorded/meta.json";
import screens from "./recorded/screens.json";

const contract = join(placesOf().app, "contract");
const schemaOf = (file: string) => JSON.parse(readFileSync(join(contract, file), "utf8"));
const kept = schemaOf("meta.schema.json");

/** Every route of the contract with the definitions its answer is written in, whichever plug-in has it. */
const routes = readdirSync(contract)
  .filter((file) => file.endsWith(".schema.json"))
  .flatMap((file) => {
    const { $defs, "x-routes": own = [] } = schemaOf(file);
    return (own as { path: string; answer: object | null }[]).map(({ path, answer }) => ({ path, answer, $defs }));
  });
/** The routes at an address below `/api/v1`: those that name it, else those with a part it fills. */
function routesAt(below: string) {
  const address = `/api/v1${below}`;
  const named = routes.filter(({ path }) => path === address);
  return named.length > 0 ? named : routes.filter(({ path }) => new RegExp(`^${path.replace(/<\w+>/g, "[^/]+")}$`).test(address));
}

describe("a schema as types", () => {
  it("has a type for all that the contract writes", () => {
    const line = { $ref: "#/$defs/Line" };
    expect(typeOf(line)).toBe("Line");
    expect(typeOf({ enum: ["free", "locked"] })).toBe('"free" | "locked"');
    expect(typeOf({ const: 1 })).toBe("1");
    expect(typeOf({ anyOf: [line, { type: "null" }] })).toBe("Line | null");
    expect(typeOf({ type: ["integer", "number"] })).toBe("number");
    expect(typeOf({ type: "array", items: { anyOf: [line, { type: "null" }] } })).toBe("ReadonlyArray<Line | null>");
    expect(typeOf({ type: "object", additionalProperties: { type: "boolean" } })).toBe(
      "Readonly<Record<string, boolean>>",
    );
    expect(
      typeOf({
        type: "object",
        properties: { a: { type: "string", description: "One." }, "b-c": { type: "null" } },
        required: ["a"],
      }),
    ).toBe('{\n  /** One. */\n  readonly a: string;\n  readonly "b-c"?: null;\n}');
  });
  it("stops at what it does not know, and is never half right", () => {
    expect(() => typeOf({ type: "date" })).toThrow("cannot type");
    expect(() => typeOf({ $ref: "other.json" })).toThrow("cannot follow");
  });
  it("names its routes by what they ask", () => {
    expect(nameOfRoute({ method: "GET", path: "/api/v1/lines/<project>" })).toBe("getLinesProject");
    expect(nameOfRoute({ method: "POST", path: "/api/v1/settings/plan" })).toBe("postSettingsPlan");
  });
  it("is one file, with its routes and their types", () => {
    const schema = {
      $defs: { Plan: { type: "object", description: "One.\n\nTwo */ three." } },
      "x-routes": [
        { method: "POST", path: "/api/v1/plan", request: { $ref: "#/$defs/Plan" }, answer: null },
      ],
    };
    const text = moduleOf(schema, "../route");
    expect(text).toContain('import type { Route } from "../route";');
    expect(text).toContain("/**\n * One.\n *\n * Two * / three.\n */\nexport type Plan = {\n};");
    expect(text).toContain(
      'export const postPlan: Route<Plan, null> = { method: "POST", path: "/api/v1/plan" };',
    );
    expect(moduleOf({}, "../route")).not.toContain("import");
  });
  it("tells a file's bytes from no body at all", () => {
    const route = { method: "GET", path: "/api/v1/questions/<id>/files/<file>", request: null, answer: { bytes: true } };
    const text = moduleOf({ "x-routes": [route] }, "../route");
    expect(text).toContain('import type { Bytes, Route } from "../route";');
    expect(text).toContain("export const getQuestionsIdFilesFile: Route<null, Bytes> =");
  });
});

describe("a recorded answer", () => {
  const Meta = kept.$defs.Meta;
  it("keeps to the schema of its route", () => {
    expect(faultsOf(recorded.data, kept["x-routes"][0].answer, kept.$defs)).toEqual([]);
  });
  it.each(Object.entries(screens))("keeps to it for every screen the host's own tests open: %s", (path, answers) => {
    const at = routesAt(path);
    expect(at.length).toBeGreaterThan(0);
    for (const { data } of answers) {
      const faults = at.map(({ answer, $defs }) => (answer === null ? (data === null ? [] : ["there is no answer"]) : faultsOf(data, answer, $defs)));
      // Two routes may share an address, one that reads and one that changes: it is an answer of either.
      expect(faults.sort((one, other) => one.length - other.length)[0]).toEqual([]);
    }
  });
  it("is found out where it does not", () => {
    const { engine: _gone, ...less } = recorded.data;
    expect(faultsOf(less, Meta, {})).toEqual(["the answer has no engine"]);
    expect(faultsOf({ ...recorded.data, more: 1 }, Meta, {})).toEqual([
      "the answer has more, which nobody declared",
    ]);
    expect(faultsOf({ ...recorded.data, push: "yes", plugins: [1] }, Meta, {}).sort()).toEqual([
      "plugins, item 0 is not string",
      "push is not boolean",
    ]);
    expect(faultsOf({ ...recorded.data, warning: 3 }, Meta, {})).toEqual(["warning is none of its choices"]);
  });
  it("is held to choices, constants and lists by name", () => {
    expect(faultsOf("b", { enum: ["a"] }, {})).toEqual(["the answer is no choice"]);
    expect(faultsOf(2, { const: 1 }, {})).toEqual(["the answer is not 1"]);
    expect(faultsOf(1, { const: 1 }, {})).toEqual([]);
    expect(faultsOf({ a: "x" }, { type: "object", additionalProperties: { type: "integer" } }, {})).toEqual([
      "a is not integer",
    ]);
    expect(faultsOf({ a: "x" }, { type: "object" }, {})).toEqual([]);
    expect(faultsOf(null, { type: ["null", "array"] }, {})).toEqual([]);
  });
});
