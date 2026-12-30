// Makes a PNG of each drawing: node render_png.js
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(__dirname).filter(f => f.endsWith('.svg'))) {
    const svg = fs.readFileSync(path.join(__dirname, f), 'utf8');
    await pg.setContent(`<body style="margin:0">${svg}</body>`);
    const el = await pg.$('svg');
    await el.screenshot({ path: path.join(__dirname, f.replace('.svg', '.png')) });
  }
  if (process.argv[2]) {
    const p2 = await b.newPage({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 1 });
    await p2.goto('file://' + path.join(__dirname, 'wiring.html'));
    await p2.waitForTimeout(800);
    await p2.screenshot({ path: process.argv[2], fullPage: true });
    console.log('scrollW', await p2.evaluate(() => document.documentElement.scrollWidth));
  }
  await b.close();
})();
