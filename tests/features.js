// دفعة: صورة لكل لعبة من الاسم + أسماء من CSV + لوجو + معاينة + تصدير JSON
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path'); const R = f => path.resolve('tests/fixtures/' + f);
(async () => {
  const b = await chromium.launch(), p = await b.newPage(), errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => d.accept());
  await p.addInitScript(() => { delete window.showDirectoryPicker; delete window.showSaveFilePicker; });
  await p.goto('file://' + path.resolve('index.html'));
  await p.setInputFiles('#pkg', [R('alpha.pkg'), R('beta.pkg')]);
  await p.waitForFunction(() => /entry/.test(document.getElementById('info').textContent));
  await p.setInputFiles('#icon', [R('beta_icon.png'), R('alpha_icon.png')]); // ترتيب مقلوب عن قصد
  await p.setInputFiles('#csv', R('titles.csv')); await p.setInputFiles('#logo', R('logo.png'));
  await p.waitForFunction(() => !!L.im); await p.waitForSelector('#adj canvas');
  await p.click('#go'); await p.waitForFunction(() => !document.getElementById('go').disabled, null, { timeout: 60000 });
  for (const [i, n] of ['alpha', 'beta'].entries()) {
    const [d] = await Promise.all([p.waitForEvent('download'), p.locator('#bt .brow button').nth(i).click()]);
    await d.saveAs(R('feat_' + n + '.pkg'));
  }
  await p.evaluate(() => { document.querySelectorAll('details').forEach(d => d.open = true); });
  await p.setInputFiles('#pkg', R('good.pkg')); await p.waitForFunction(() => /good.pkg/.test(document.getElementById('info').textContent));
  const [d] = await Promise.all([p.waitForEvent('download'), p.locator('#oname button', { hasText: 'JSON' }).click()]);
  await d.saveAs(R('good.json'));
  console.log(JSON.stringify({ errs })); await b.close(); process.exit(errs.length ? 3 : 0);
})();
