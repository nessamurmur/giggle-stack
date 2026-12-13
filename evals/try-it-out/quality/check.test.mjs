// Each mechanical check fails on a widget built to break it, and the pilot's good widget passes them all.
import { readFileSync } from "node:fs";
import { test } from "node:test";
import assert from "node:assert/strict";
import { check } from "./check.mjs";

const live = (button, result = "") => `<button id="b">${button}</button><p id="r" aria-live="polite">${result}</p>`;
const bad = {
  renders: `<script>throw new Error("boom")</script><p>Hi</p><button onclick="this.textContent='ok'">Go</button>`,
  "fits-phone": `<div style="width:520px">wide table</div>${live("Go")}<script>b.onclick=()=>r.textContent="done"</script>`,
  "named-controls": `<button id="b"><svg width="12" height="12"></svg></button><p aria-live="polite" id="r"></p><script>b.onclick=()=>r.textContent="done"</script>`,
  "keyboard-reachable": `<div role="button" id="b">Go</div><p aria-live="polite" id="r"></p><script>b.onclick=()=>r.textContent="done"</script>`,
  "clean-numbers": `${live("Add", "0.30000000000000004")}<script>b.onclick=()=>r.textContent="1"</script>`,
  interactive: `<p>The rule is static text.</p>`,
  "controls-respond": `${live("Does nothing", "Same")}`,
  "result-in-view": `<button id="b">Go</button><div style="height:1400px"></div><p aria-live="polite" id="r">before</p><script>b.onclick=()=>r.textContent="after"</script>`,
  announced: `<button id="b">Go</button><p id="r">before</p><script>b.onclick=()=>r.textContent="after"</script>`,
  "stays-local": `${live("Send")}<script>b.onclick=()=>{fetch("https://example.com/save").catch(()=>{});r.textContent="sent"}</script>`,
  "no-errors-on-use": `${live("Go")}<script>b.onclick=()=>{r.textContent="half";null.x}</script>`,
  "reset-restores": `<button id="b">Add</button><button id="z">Reset</button><p aria-live="polite" id="r">0</p><script>let n=0;b.onclick=()=>r.textContent=++n;z.onclick=()=>r.textContent=n</script>`,
  "still-when-reduced": `${live("Go", "0")}<script>let n=0;setInterval(()=>r.textContent=++n,200);b.onclick=()=>r.textContent="x"</script>`,
};

for (const [name, html] of Object.entries(bad)) {
  test(`${name} fails on its broken fixture`, async () => {
    const r = await check(html);
    assert.equal(r[name].status, "fail", `${name}: ${JSON.stringify(r[name])}`);
  });
}

test("the pilot's good widget passes every check", async () => {
  const r = await check(readFileSync(new URL("pilot/good.html", import.meta.url), "utf8"));
  const failing = Object.entries(r).filter(([, v]) => v.status === "fail");
  assert.deepEqual(failing, []);
});
