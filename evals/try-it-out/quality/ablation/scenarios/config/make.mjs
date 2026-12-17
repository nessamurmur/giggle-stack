// Candidate transfer questions, answered by running the scenario's code.
import { loadConfig } from "./code/config.mjs";

const cases = {
  "locked": [{ port: 3000, locked: ["port"] }, { APP_PORT: "8080" }, "port"],
  "number": [{ port: 3000 }, { APP_PORT: "8080" }, "port"],
  "string-stays-string": [{ build: "7" }, { APP_BUILD: "8" }, "build"],
  "new-key-is-string": [{ port: 3000 }, { APP_RETRIES: "5" }, "retries"],
  "bad-number": [{ timeout: 30 }, { APP_TIMEOUT: "60s" }, "timeout"],
  "nested": [{ db: { port: 5432 } }, { APP_DB__PORT: "6000" }, "db.port"],
  "single-underscore": [{ db: { port: 5432 } }, { APP_DB_PORT: "6000" }, "db.port"],
  "single-underscore-key": [{ db: { port: 5432 } }, { APP_DB_PORT: "6000" }, "db_port"],
  "camel-case": [{ maxConn: 10 }, { APP_MAXCONN: "20" }, "maxConn"],
  "empty-deletes": [{ db: { host: "db1" } }, { APP_DB__HOST: "" }, "db.host"],
  "empty-on-locked": [{ db: { host: "db1" }, locked: ["db.host"] }, { APP_DB__HOST: "" }, "db.host"],
  "locked-parent": [{ db: { host: "db1" }, locked: ["db"] }, { APP_DB__HOST: "db2" }, "db.host"],
  "append": [{ tags: ["web"] }, { APP_TAGS: "+beta" }, "tags"],
  "replace-array": [{ tags: ["web"] }, { APP_TAGS: "beta,canary" }, "tags"],
  "append-numbers": [{ ports: [80] }, { APP_PORTS: "+443,8443" }, "ports"],
  "plus-on-string": [{ mode: "fast" }, { APP_MODE: "+slow" }, "mode"],
  "plus-on-number": [{ workers: 2 }, { APP_WORKERS: "+3" }, "workers"],
  "bool-one": [{ debug: false }, { APP_DEBUG: "1" }, "debug"],
  "nest-into-string": [{ cache: "off" }, { APP_CACHE__TTL: "60" }, "cache"],
  "delete-then-nest": [{ db: { host: "db1", port: 5432 } }, { APP_DB: "", APP_DB__PORT: "6000" }, "db"],
};

function lookup(config, key) {
  return key.split(".").reduce((node, part) => (node == null ? undefined : node[part]), config);
}

function question(file, env, key) {
  const lines = Object.entries(env).map(([name, value]) => `${name}=${value}`);
  return `Config file:\n~~~~json\n${JSON.stringify(file)}\n~~~~\nEnvironment variables (nothing after = means the variable is set to an empty string):\n~~~~text\n${lines.join("\n")}\n~~~~\nWhat is the final value of \`${key}\`?`;
}

const out = Object.entries(cases).map(([id, [file, env, key]]) => {
  const value = lookup(loadConfig(file, env), key);
  const answer = value === undefined ? "missing" : JSON.stringify(value).toLowerCase().replace(/\s+/g, "");
  return { id, input: question(file, env, key), answer };
});
console.log(JSON.stringify(out, null, 1));
