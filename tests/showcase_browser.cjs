// Run through ShowcaseTests so publication and credentials are disposable.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const {chromium} = require('playwright-core');

async function check() {
  const url = process.env.GUIDE_URL;
  assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/docs$/);
  const key = process.env.GUIDE_KEY;
  delete process.env.GUIDE_KEY;
  delete process.env.ALGAMASK_DOCS_ADMIN_TOKEN;
  const browser = await chromium.launch({channel: 'chrome'});
  try {
    const page = await browser.newPage({reducedMotion: 'reduce'});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const action = name => page.click('[data-action="' + name + '"]');
    await page.goto(url + '?view=guide#ai');
    await page.reload();
    await page.waitForSelector('#ai');
    assert.ok(Math.abs((await page.locator('#ai').boundingBox()).y - 98) < 3);
    for (const width of [320, 360, 390, 768, 1024, 1366, 1440, 1920]) {
      await page.setViewportSize({width, height: 840});
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    }
    await page.keyboard.press('/');
    await page.keyboard.type('zznomatch');
    await page.waitForSelector('#empty');
    await page.fill('input[type=search]', 'System architecture');
    assert.equal(await page.locator('h2 mark').count(), 1);
    await page.keyboard.press('Enter');
    await page.waitForURL(url + '?view=guide#architecture');
    await page.click('#architecture summary');
    await page.waitForSelector('#architecture details[open] p');
    const download = page.waitForEvent('download');
    await action('markdown');
    const md = await fs.readFile(await (await download).path(), 'utf8');
    assert.ok(md.includes('Flutter / Dart → FastAPI') && md.includes('Recall@3'));
    assert.ok(!md.includes(key));
    await page.evaluate(() => {
      window.print = () => {
        document.body.dataset.printed = String(!document.querySelector('details:not([open])'));
      };
    });
    await action('pdf');
    await page.waitForSelector('body[data-printed=true]');

    await page.goto(url + '/admin');
    await page.fill('#key', key);
    await page.click('form button');
    await page.selectOption('#mode', 'scheduled');
    await page.fill('#duration', '3');
    assert.equal(await page.inputValue('#end'), '2027-06-10T02:59');
    await action('member');
    await page.fill('.name', 'QA');
    await page.fill('.email', 'qa@example.org');
    await page.fill('.role', 'Test');
    await page.setInputFiles('.person input[type=file]', {
      name: 'sample.png', mimeType: 'image/png', buffer: await page.screenshot()
    });
    await page.waitForSelector('.person img');
    assert.equal(await page.locator('.person img').evaluate(img => img.naturalWidth), 320);
    await action('unphoto');
    await page.setInputFiles('.person input[type=file]', {
      name: 'large.png', mimeType: 'image/png', buffer: Buffer.alloc(10_000_001)
    });
    await page.waitForSelector('#message:has-text("valid portrait")');
    assert.equal(await page.textContent('.person .portrait'), 'Q');
    await page.fill('#headline', 'Private <script>alert(1)</script>');
    await page.locator('#blocks section .copy').first().fill('[x](javascript:bad) <svg onload="bad">');
    await action('preview');
    assert.equal(await page.locator('main script, main a[href^="javascript:"], .copy svg').count(), 0);
    await action('back');
    assert.equal(await page.evaluate(() => {
      const event = new Event('beforeunload', {cancelable: true});
      window.dispatchEvent(event);
      return event.defaultPrevented;
    }), true);
    await action('draft');
    await page.waitForSelector('#message:has-text("Draft saved")');
    assert.ok(!(await (await fetch(url + '/data')).text()).includes('Private <script>'));
    page.on('dialog', dialog => dialog.accept());
    await action('logout');
    await page.waitForSelector('#key');
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

check().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
