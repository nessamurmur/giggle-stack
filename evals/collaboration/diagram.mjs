import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { marked } from "marked";
import { chromium } from "playwright";

const [reply, output] = process.argv.slice(2);
if (!reply || !output) throw Error("Usage: node diagram.mjs reply.md screenshot-prefix");
const html = marked.parse(readFileSync(reply, "utf8"));
const browser = await chromium.launch();
try {
  for (const width of [320, 736]) {
    const page = await browser.newPage({
      viewport: { width, height: 640 }, javaScriptEnabled: false, offline: true,
    });
    await page.goto(pathToFileURL(reply).href);
    await page.setContent(`<style>
      body { font: 16px/1.5 sans-serif; overflow-wrap: anywhere }
      img { max-width: 100% }
      pre { white-space: pre-wrap }
    </style>${html}`);
    const pictures = page.locator("img:visible");
    const loaded = await pictures.evaluateAll(images => images.filter(img => img.naturalWidth > 0).length);
    const total = await page.locator("img").count();
    const source = await page.locator('pre code[class~="language-mermaid" i]:visible').count();
    const screenshot = `${output}-${width}.png`;
    await page.screenshot({ path: screenshot, fullPage: true });
    console.log(`${screenshot} · visible images ${loaded}/${total} · exposed Mermaid blocks ${source}`);
    if (!loaded || loaded !== total || source) process.exitCode = 1;
    await page.close();
  }
} finally {
  await browser.close();
}
