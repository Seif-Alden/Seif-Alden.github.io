// node tests/run.js <index.html> <input.pkg> <output.pkg> [patch]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [html, pkg, out, mode] = process.argv.slice(2);
  const b = await chromium.launch(), p = await b.newPage(), errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(html));
  await p.setInputFiles('#pkg', path.resolve(pkg));
  await p.waitForFunction(() => /entry|✗/.test(document.getElementById('info').textContent));
  await p.setInputFiles('#icon', path.resolve('tests/fixtures/new_icon.png'));
  await p.setInputFiles('#bg', path.resolve('tests/fixtures/new_bg.png'));
  await p.fill('#title', 'عنوان جديد');
  if (mode === 'patch') await p.check('#pm');
  await p.click('#go');
  await p.waitForFunction(() => !document.getElementById('go').disabled, null, { timeout: 120000 });
  const log = await p.$$eval('#log div', d => d.map(x => x.textContent)), has = await p.evaluate(() => !!S.out);
  if (has) { const b64 = await p.evaluate(async () => { const a = new Uint8Array(await S.out.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode.apply(null, a.subarray(i, i + 32768)); return btoa(s); }); fs.writeFileSync(out, Buffer.from(b64, 'base64')); }
  console.log(JSON.stringify({ produced: has, last: log[log.length - 1], errs }));
  await b.close(); process.exit(has && !errs.length ? 0 : 3);
})();
