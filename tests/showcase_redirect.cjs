// Run against the release build with the production API base. All traffic stays in Chrome.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');
const {rewrites} = require('../vercel.json');
const build = path.resolve(__dirname, '../apps/flutter/build/web');
const api = 'https://algamask-api-svqk.onrender.com';
const frontend = 'https://guide.test';
const full = '/docs?view=guide&lang=en#ai';

async function check(browser, mobile) {
  const page = await browser.newPage(mobile ? {
    viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true
  } : {});
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin === api) {
      return route.fulfill({contentType: 'text/html', body: '<a href="#demo">Next</a>'});
    }
    const rule = rewrites.find(item => item.source === url.pathname);
    let file = rule ? rule.destination : url.pathname;
    if (url.origin === 'https://www.gstatic.com') {
      file = file.replace(/^\/flutter-canvaskit\/[^/]+\//, '/canvaskit/');
    } else if (url.origin !== frontend) return route.abort();
    const target = path.join(build, file);
    if (!target.startsWith(build + path.sep) || !fs.existsSync(target)) return route.abort();
    return route.fulfill({path: target});
  });
  const routes = mobile ? [full, '/docs/admin'] : [
    '/docs', '/docs/', '/docs#ai', '/docs?view=guide', full, '/docs/admin',
    '/docs/admin/', '/docs/?x=a%20b%2Fc&x=two&empty=&next=https%3A%2F%2Finvalid.test#ai'
  ];
  for (const route of routes) {
    const expected = new URL(api + route);
    expected.pathname = expected.pathname.replace(/\/$/, '');
    await page.goto(frontend + route, {waitUntil: 'commit'});
    await page.waitForURL(url => url.origin === api, {timeout: 15000});
    const actual = new URL(page.url());
    for (const field of ['origin', 'pathname', 'search', 'hash']) {
      assert.equal(actual[field], expected[field], route + ' ' + field);
    }
    if (route === full) {
      await page.reload();
      assert.equal(page.url(), api + full);
      await page.click('a');
      await page.goBack();
      assert.equal(page.url(), api + full);
      await page.goForward();
      assert.equal(page.url(), api + full.replace('#ai', '#demo'));
    }
    console.log(mobile ? 'mobile' : 'desktop', route, 'OK');
  }
  await page.close();
}

(async () => {
  const executablePath = process.env.ALGAMASK_TEST_CHROMIUM;
  const browser = await chromium.launch(executablePath ? {executablePath} : {channel: 'chrome'});
  try {
    await check(browser, false);
    await check(browser, true);
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
