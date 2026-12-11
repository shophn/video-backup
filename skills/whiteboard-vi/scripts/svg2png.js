const {chromium} = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch();
  for (const dir of process.argv.slice(2)) {
    for (const f of fs.readdirSync(dir).filter(x => x.endsWith('.svg'))) {
      const svg = fs.readFileSync(path.join(dir, f), 'utf8');
      const m = svg.match(/width="(\d+)" height="(\d+)"/);
      const p = await b.newPage({viewport: {width: +m[1], height: +m[2]}, deviceScaleFactor: 1});
      await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
      await p.screenshot({path: path.join(dir, f.replace('.svg', '.png'))});
      await p.close();
    }
  }
  await b.close();
})();
