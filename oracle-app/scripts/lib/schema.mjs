// The contract's schemas, read twice: into TypeScript for the app, and against
// a recorded answer for the tests. Only what `oracle/contract` writes is known
// here; anything else is an error, so no type is ever half right.

const PREFIX = "#/$defs/";
const SCALARS = { string: "string", integer: "number", number: "number", boolean: "boolean", null: "null" };

const nameOf = (ref) => {
  if (!ref.startsWith(PREFIX)) throw new Error(`a reference this cannot follow: ${ref}`);
  return ref.slice(PREFIX.length);
};

/** A description as a comment, in front of what it describes. */
function noteOf({ description }, indent = "") {
  if (description === undefined) return "";
  const lines = description.replaceAll("*/", "* /").split("\n");
  if (lines.length === 1) return `${indent}/** ${lines[0]} */\n`;
  const said = lines.map((line) => `${indent} * ${line}`.trimEnd() + "\n");
  return `${indent}/**\n${said.join("")}${indent} */\n`;
}

const many = (names) => [...new Set(names)].join(" | ");
const quoted = (key) => (/^[A-Za-z_$][\w$]*$/.test(key) ? key : JSON.stringify(key));

/** One schema as a TypeScript type. */
export function typeOf(schema) {
  if (schema.$ref !== undefined) return nameOf(schema.$ref);
  if (schema.const !== undefined) return JSON.stringify(schema.const);
  if (schema.enum !== undefined) return many(schema.enum.map((choice) => JSON.stringify(choice)));
  const either = schema.anyOf ?? schema.oneOf;
  if (either !== undefined) return many(either.map(typeOf));
  if (Array.isArray(schema.type)) {
    return many(schema.type.map((type) => typeOf({ ...schema, type })));
  }
  if (schema.type === "array") return `ReadonlyArray<${typeOf(schema.items)}>`;
  if (schema.type === "object") return objectOf(schema);
  const scalar = SCALARS[schema.type];
  if (scalar === undefined) throw new Error(`a schema this cannot type: ${JSON.stringify(schema)}`);
  return scalar;
}

function objectOf({ properties = {}, required = [], additionalProperties }) {
  const fields = Object.entries(properties);
  if (fields.length === 0 && typeof additionalProperties === "object") {
    return `Readonly<Record<string, ${typeOf(additionalProperties)}>>`;
  }
  const lines = fields.map(([key, field]) => {
    const name = quoted(key) + (required.includes(key) ? "" : "?");
    return `${noteOf(field, "  ")}  readonly ${name}: ${typeOf(field)};\n`;
  });
  return `{\n${lines.join("")}}`;
}

/** A route's name in the app: `GET /api/v1/lines/<project>` is `getLinesProject`. */
export function nameOfRoute({ method, path }) {
  const words = path.replace(/^\/api\/v\d+\//, "").split(/[^A-Za-z0-9]+/).filter(Boolean);
  const big = words.map((word) => word[0].toUpperCase() + word.slice(1));
  return method.toLowerCase() + big.join("");
}

/** What goes one way over a route: a declared type, a file's bytes, or no body. */
function said(part) {
  if (part === null) return "null";
  return part.bytes === true ? "Bytes" : typeOf(part);
}

/** The whole file of types and routes one schema stands for. */
export function moduleOf(schema, routeFrom) {
  const defs = Object.entries(schema.$defs ?? {});
  const routes = schema["x-routes"] ?? [];
  const types = defs.map(([name, def]) => `${noteOf(def)}export type ${name} = ${typeOf(def)};\n`);
  const named = routes.map((route) => {
    const type = `Route<${said(route.request)}, ${said(route.answer)}>`;
    const value = `{ method: ${JSON.stringify(route.method)}, path: ${JSON.stringify(route.path)} }`;
    return `export const ${nameOfRoute(route)}: ${type} = ${value};\n`;
  });
  const bytes = routes.some(({ request, answer }) => request?.bytes || answer?.bytes);
  const used = bytes ? "Bytes, Route" : "Route";
  const uses = named.length > 0 ? [`import type { ${used} } from ${JSON.stringify(routeFrom)};\n`] : [];
  return [...uses, ...types, ...named].join("\n");
}

/** What in a value does not keep to a schema, as sentences; none where it does. */
export function faultsOf(value, schema, defs, at = "the answer") {
  if (schema.$ref !== undefined) return faultsOf(value, defs[nameOf(schema.$ref)], defs, at);
  const either = schema.anyOf ?? schema.oneOf;
  if (either !== undefined) {
    const kept = either.some((one) => faultsOf(value, one, defs, at).length === 0);
    return kept ? [] : [`${at} is none of its choices`];
  }
  if (schema.const !== undefined) return value === schema.const ? [] : [`${at} is not ${schema.const}`];
  if (schema.enum !== undefined) return schema.enum.includes(value) ? [] : [`${at} is no choice`];
  const types = [schema.type].flat();
  if (!types.some((type) => isA(value, type))) return [`${at} is not ${types.join(" or ")}`];
  if (Array.isArray(value)) {
    return value.flatMap((item, index) => faultsOf(item, schema.items, defs, `${at}, item ${index}`));
  }
  if (value === null || typeof value !== "object") return [];
  const { properties = {}, required = [], additionalProperties } = schema;
  return [
    ...required.filter((key) => !(key in value)).map((key) => `${at} has no ${key}`),
    ...Object.entries(value).flatMap(([key, part]) => {
      if (properties[key] !== undefined) return faultsOf(part, properties[key], defs, key);
      if (typeof additionalProperties === "object") return faultsOf(part, additionalProperties, defs, key);
      return additionalProperties === false ? [`${at} has ${key}, which nobody declared`] : [];
    }),
  ];
}

function isA(value, type) {
  if (type === "null") return value === null;
  if (type === "array") return Array.isArray(value);
  if (type === "object") return value !== null && typeof value === "object" && !Array.isArray(value);
  if (type === "integer") return Number.isInteger(value);
  return typeof value === type;
}
