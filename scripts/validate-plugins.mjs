#!/usr/bin/env node

// Port of cursor/plugins scripts/validate-plugins.mjs. Validates the marketplaces and the Cursor manifest against
// Cursor's schemas, read from a cursor/plugins checkout ($PSTACK_REPO, default .pstack), and checks that every
// manifest of a plugin names the same version.

import { readFileSync, existsSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import Ajv from "ajv";
import addFormats from "ajv-formats";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, "..");
const upstream = resolve(root, process.env.PSTACK_REPO ?? ".pstack");

function loadJSON(path) {
  return JSON.parse(readFileSync(path, "utf-8"));
}

const marketplaceSchema = loadJSON(resolve(upstream, "schemas/marketplace.schema.json"));
const pluginSchema = loadJSON(resolve(upstream, "schemas/plugin.schema.json"));

const ajv = new Ajv({ allErrors: true });
addFormats(ajv);

const validateMarketplace = ajv.compile(marketplaceSchema);
const validatePlugin = ajv.compile(pluginSchema);

let errors = 0;

function fail(message) {
  console.error(`ERROR: ${message}`);
  errors++;
}

function report(validate) {
  for (const err of validate.errors) {
    const detail =
      err.keyword === "additionalProperties" ? `${err.message}: "${err.params.additionalProperty}"` : err.message;
    console.error(`  ${err.instancePath || "/"}: ${detail}`);
  }
}

// 1. Validate the Cursor marketplace against Cursor's schema. The Claude marketplace lists pstack from a git
// source, which Cursor's schema does not allow, so CI checks it with `claude plugin validate` instead.
const marketplaces = {};
for (const harness of [".cursor-plugin", ".claude-plugin"]) {
  const path = resolve(root, harness, "marketplace.json");
  if (!existsSync(path)) {
    fail(`${harness}/marketplace.json not found`);
    continue;
  }
  marketplaces[harness] = loadJSON(path);
  if (harness === ".cursor-plugin" && !validateMarketplace(marketplaces[harness])) {
    fail(`${harness}/marketplace.json schema validation failed:`);
    report(validateMarketplace);
  }
}
if (errors > 0) process.exit(1);

// 2. Validate each plugin
for (const entry of marketplaces[".cursor-plugin"].plugins ?? []) {
  const pluginDir = resolve(root, entry.source);
  const pluginJsonPath = resolve(pluginDir, ".cursor-plugin/plugin.json");

  if (!existsSync(pluginDir)) {
    fail(`Plugin "${entry.name}": source directory "${entry.source}" does not exist`);
    continue;
  }
  if (!existsSync(pluginJsonPath)) {
    fail(`Plugin "${entry.name}": missing .cursor-plugin/plugin.json in "${entry.source}"`);
    continue;
  }

  const pluginJson = loadJSON(pluginJsonPath);
  if (!validatePlugin(pluginJson)) {
    fail(`Plugin "${entry.name}": plugin.json schema validation failed (${entry.source}/.cursor-plugin/plugin.json):`);
    report(validatePlugin);
  }
  if (pluginJson.name && pluginJson.name !== entry.name) {
    fail(`Plugin "${entry.name}": marketplace name does not match plugin.json name "${pluginJson.name}"`);
  }
}

// Claude Code finds this plugin's skills and hooks by folder, so a .claude-plugin/plugin.json is optional here.
// Upstream requires one because pstack's Claude tree ships it.
// The pinned pstack entry has a git source, and tests/test_pstack_contract.py checks it.
const localEntries = (m) => (m.plugins ?? []).filter((entry) => typeof entry.source === "string");
for (const entry of localEntries(marketplaces[".claude-plugin"])) {
  const pluginDir = resolve(root, entry.source);
  if (!existsSync(pluginDir)) {
    fail(`Plugin "${entry.name}": Claude marketplace source "${entry.source}" does not exist`);
    continue;
  }
  const pluginJsonPath = resolve(pluginDir, ".claude-plugin/plugin.json");
  const pluginJson = existsSync(pluginJsonPath) ? loadJSON(pluginJsonPath) : {};
  if (pluginJson.name && pluginJson.name !== entry.name) {
    fail(`Plugin "${entry.name}": Claude marketplace name does not match .claude-plugin/plugin.json name "${pluginJson.name}"`);
  }
}

const manifestPaths = [".cursor-plugin/plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json", "plugin.json"];
const sources = new Map();
for (const entry of Object.values(marketplaces).flatMap(localEntries)) {
  sources.set(resolve(root, entry.source), entry.name);
}

// Codex stores an installed plugin under its version, so the Cursor and Codex manifests must each name one.
const requiredVersion = [".cursor-plugin/plugin.json", ".codex-plugin/plugin.json"];
for (const [pluginDir, name] of sources) {
  for (const path of requiredVersion) {
    const manifest = resolve(pluginDir, path);
    if (existsSync(manifest) && loadJSON(manifest).version === undefined) {
      fail(`Plugin "${name}": ${manifest.slice(root.length + 1)} has no version`);
    }
  }
  const versions = manifestPaths
    .map((path) => resolve(pluginDir, path))
    .filter((path) => existsSync(path))
    .map((path) => ({ path, version: loadJSON(path).version }))
    .filter(({ version }) => version !== undefined);

  if (new Set(versions.map(({ version }) => version)).size > 1) {
    fail(`Plugin "${name}": manifest versions differ:`);
    for (const { path, version } of versions) {
      console.error(`  ${path.slice(root.length + 1)}: ${version}`);
    }
  }
}

// 3. Report results
if (errors > 0) {
  console.error(`\nValidation failed with ${errors} error(s).`);
  process.exit(1);
} else {
  console.log("All plugins validated successfully.");
  process.exit(0);
}
