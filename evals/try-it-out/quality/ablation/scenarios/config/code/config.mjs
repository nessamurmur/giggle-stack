// Load app settings: a JSON config file, overridden by APP_* environment variables.
// Usage: node config.mjs config.json   (prints the merged config as JSON)
import { readFileSync } from "node:fs";

const PREFIX = "APP_";

function envPath(name) {
  return name.slice(PREFIX.length).toLowerCase().split("__");
}

function isObject(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseLike(raw, current) {
  if (typeof current === "number") return Number(raw);
  if (typeof current === "boolean") return raw === "true";
  return raw;
}

function applyOverride(config, path, raw) {
  const key = path.at(-1);
  let parent = config;
  for (const part of path.slice(0, -1)) {
    if (!isObject(parent[part])) parent[part] = {};
    parent = parent[part];
  }

  if (raw === "") {
    delete parent[key];
    return;
  }

  const current = parent[key];
  if (Array.isArray(current)) {
    const append = raw.startsWith("+");
    const items = (append ? raw.slice(1) : raw).split(",").map((item) => parseLike(item, current[0]));
    parent[key] = append ? [...current, ...items] : items;
    return;
  }
  if (typeof current === "number" && Number.isNaN(Number(raw))) return;
  parent[key] = parseLike(raw, current);
}

export function loadConfig(file, env = process.env) {
  const { locked = [], ...config } = structuredClone(file);
  const names = Object.keys(env)
    .filter((name) => name.startsWith(PREFIX))
    .sort();
  for (const name of names) {
    const path = envPath(name);
    if (locked.includes(path.join("."))) continue;
    applyOverride(config, path, env[name]);
  }
  return config;
}

if (import.meta.main) {
  const file = JSON.parse(readFileSync(process.argv[2], "utf8"));
  console.log(JSON.stringify(loadConfig(file), null, 2));
}
