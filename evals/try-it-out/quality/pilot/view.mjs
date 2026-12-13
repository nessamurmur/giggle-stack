// A text window onto a widget for a reader agent. Usage: node view.mjs <widget.html> [action...]
// Replays the actions from a fresh load: "3" presses control 3, "4=text" types text into control 4 (\n is a new line).
// Prints the visible text and the numbered controls after the last action.
import { existsSync, readFileSync } from "node:fs";
import { activate, chromium, controls, open } from "../check.mjs";

const [file, ...actions] = process.argv.slice(2);
const browser = await chromium.launch(existsSync("/usr/bin/chromium") ? { executablePath: "/usr/bin/chromium" } : {});
try {
  const { p } = await open(browser, readFileSync(file, "utf8"));
  for (const a of actions) {
    const list = await controls(p);
    const [n, text] = a.split(/=(.*)/s);
    const c = list.find(c => String(c.i + 1) === n);
    if (!c) { console.log(`No control ${n}. Stopped before "${a}".`); break; }
    if (c.disabled) { console.log(`Control ${n} is disabled. Stopped before "${a}".`); break; }
    if (text !== undefined) {
      await p.locator(`[data-wcheck="${c.i}"]`).fill(text.replaceAll("\\n", "\n"));
      await p.waitForTimeout(250);
    } else await activate(p, c);
  }
  const text = await p.evaluate(() => document.body.innerText.trim());
  const list = await controls(p);
  console.log(text + "\n\n--- controls ---");
  for (const c of list) {
    const value = await p.locator(`[data-wcheck="${c.i}"]`).evaluate(n => n.value ?? "");
    console.log(`${c.i + 1}. ${c.kind}${c.disabled ? " (disabled)" : ""}: ${c.name}${value && c.kind === "text" ? ` [value: ${JSON.stringify(value).slice(0, 200)}]` : ""}`);
  }
} finally { await browser.close(); }
