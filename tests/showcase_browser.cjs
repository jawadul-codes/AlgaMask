// Run through ShowcaseTests so publication and credentials are disposable.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const {chromium} = require('playwright-core');
const widths = [320, 360, 375, 390, 768, 1024, 1366, 1440, 1920];

async function privateTeamChecks(browser, url, photo) {
  const reader = await browser.newPage();
  const privateValues = ['Isolated QA', 'a'.repeat(60) + '@example.org', 'Test ' + 'A'.repeat(90), photo];
  const check = text => {
    for (const value of privateValues) assert.ok(!text.includes(value), 'Private profile leaked');
  };
  for (const path of ['', '/data', '/access', '/admin/state']) {
    const response = await reader.request.get(url + path);
    assert.equal(response.status(), path === '/admin/state' ? 401 : 200);
    check(await response.text());
  }
  await reader.goto(url);
  await reader.waitForSelector('#team');
  check(await reader.content());
  const [file] = await Promise.all([reader.waitForEvent('download'), reader.click('[data-action=markdown]')]);
  check(await fs.readFile(await file.path(), 'utf8'));
  await reader.evaluate(() => { window.print = () => { window.printHTML = document.body.innerHTML; }; });
  await reader.click('[data-action=pdf]');
  await reader.waitForFunction(() => window.printHTML !== undefined);
  check(await reader.evaluate(() => window.printHTML));

  // Exercise populated reader markup and export in this tab only, without publishing a profile.
  await reader.route('**/docs/data?*', async route => {
    const data = await (await route.fetch()).json();
    data.page.people = [{name: 'Sample', email: 'sample@example.org', role: 'QA',
      contribution: 'Browser fixture', photo: ''}];
    await route.fulfill({json: data});
  }, {times: 1});
  await reader.reload();
  await reader.waitForSelector('#team a[href="mailto:sample@example.org"]');
  const [sample] = await Promise.all([reader.waitForEvent('download'), reader.click('[data-action=markdown]')]);
  assert.ok((await fs.readFile(await sample.path(), 'utf8')).includes('Browser fixture'));
  await reader.close();
}

async function visibilityChecks(browser, url) {
  const page = await browser.newPage();
  page.setDefaultTimeout(4500);
  await page.clock.install();
  await page.addInitScript(() => {
    window.hiddenForTest = true;
    Object.defineProperty(document, 'hidden', {get: () => window.hiddenForTest});
  });
  const visible = show => page.evaluate(show => {
    window.hiddenForTest = !show;
    document.dispatchEvent(new Event('visibilitychange'));
  }, show);
  let calls = 0;
  page.on('request', req => { if (req.url().includes('/docs/data?')) calls++; });
  await page.goto(url + '?view=guide#ai');
  await page.clock.fastForward(300000);
  assert.equal(calls, 0);
  await visible(true);
  await page.waitForSelector('#ai');
  assert.equal(await page.locator('main section').count(), 33);
  assert.equal(calls, 1);
  await visible(false);
  await page.clock.fastForward(300000);
  assert.equal(calls, 1);
  await Promise.all([page.waitForResponse('**/docs/data?version=1'), visible(true)]);
  await page.waitForSelector('#ai');
  await page.setViewportSize({width: 360, height: 720});
  await page.keyboard.press('/');
  assert.equal(await page.evaluate(() => document.activeElement.type), 'search');
  await page.keyboard.press('Escape');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'menu');
  await page.evaluate(() => {
    document.querySelector('#ai h2').prepend('A'.repeat(100));
    document.querySelector('#rag .copy').append('Z'.repeat(5000));
    document.querySelector('#api').append('/' + 'path'.repeat(80));
  });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  await page.close();
}

async function recoveryChecks(browser, url) {
  const page = await browser.newPage();
  page.setDefaultTimeout(16000);
  const pattern = '**/docs/data?*';
  for (const failure of [500, 502, 403, 'offline', 'timeout']) {
    await page.route(pattern, async route => {
      if (failure === 'offline') return route.abort();
      if (failure === 'timeout') {
        await new Promise(resolve => setTimeout(resolve, 10500));
        return route.abort().catch(() => {});
      }
      await route.fulfill({status: failure, json: {detail: 'Test failure'}});
    }, {times: 1});
    await page.goto(url + '?failure=' + failure + '#ai');
    await page.waitForSelector('.loading a');
    assert.equal(await page.locator('main section').count(), 0);
    await page.click('.loading a');
    await page.waitForSelector('#ai');
  }
  let calls = 0;
  let release;
  const held = new Promise(resolve => { release = resolve; });
  await page.route(pattern, async route => {
    calls++;
    await held;
    await route.continue();
  });
  await Promise.all([
    page.waitForRequest(pattern),
    page.evaluate(() => {
      for (let i = 0; i < 10; i++) document.querySelector('[data-action=refresh]').click();
      document.dispatchEvent(new Event('visibilitychange'));
    })
  ]);
  const response = page.waitForResponse(pattern);
  release();
  await response;
  assert.equal(calls, 1);
  await page.unroute(pattern);
  await Promise.all([page.waitForEvent('load'), page.evaluate(() =>
    window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true})))]);
  await page.waitForSelector('#ai');
  await page.close();
}

async function accessChecks(browser, url, key) {
  const page = await browser.newPage();
  page.setDefaultTimeout(7000);
  const admin = async body => {
    const response = await fetch(url + '/admin/state', {
      method: body ? 'POST' : 'GET', headers: {Authorization: 'Bearer ' + key},
      body: JSON.stringify(body)
    });
    assert.equal(response.status, 200);
    return response.json();
  };
  let state = await admin();
  const save = async update => { state = await admin({...update, revision: state.revision}); };
  const visibility = visible => page.evaluate(visible => {
    Object.defineProperty(document, 'hidden', {configurable: true, value: !visible});
    document.dispatchEvent(new Event('visibilitychange'));
  }, visible);
  const exports = ['pdf', 'markdown'];
  let leaked = false;
  page.on('download', () => { leaked = true; });
  await page.exposeFunction('unexpectedPrint', () => { leaked = true; });
  await page.addInitScript(() => { window.print = window.unexpectedPrint; });
  for (const format of exports) {
    const open = async () => {
      await page.goto(url);
      await page.waitForSelector('#ai');
    };
    const trigger = () => page.click('[data-action=' + format + ']');
    await open();
    await page.route('**/docs/access', route => route.abort(), {times: 1});
    await trigger();
    await page.waitForSelector('#message:not(:empty)');
    const headline = 'Local edition ' + state.version;
    await save({action: 'publish', page: {...state.page, headline}});
    await trigger();
    await page.waitForSelector('h1:has-text("' + headline + '")');
    await save({action: 'access', access: {mode: 'off'}});
    await trigger();
    await page.waitForSelector('.loading a');
    await save({action: 'access', access: {mode: 'on'}});
    await open();
    await save({action: 'access', access: {mode: 'scheduled',
      start: '2020-01-01T00:00Z', end: '2020-01-02T00:00Z'}});
    await trigger();
    await page.waitForSelector('.loading a');
    await save({action: 'access', access: {mode: 'on'}});
  }
  assert.equal(leaked, false);
  await page.goto(url);
  await page.waitForSelector('#ai');
  // A response from before suspension must not close the guide after the tab returns.
  for (const fallback of [false, true]) {
    if (fallback) {
      await page.route('**/docs/data?*', route => route.fulfill({status: 502}), {times: 1});
    }
    const pending = Promise.withResolvers();
    await page.route(fallback ? '**/docs/access' : '**/docs/data?*', pending.resolve, {times: 1});
    await page.click('[data-action=refresh]');
    const stale = await pending.promise;
    await visibility(false);
    await visibility(true);
    if (fallback) await stale.abort();
    else await stale.fulfill({status: 403});
    await page.waitForSelector('#ai');
  }
  await visibility(false);
  await save({action: 'publish', page: {...state.page, headline: 'Updated while hidden'}});
  await visibility(true);
  await page.waitForSelector('h1:has-text("Updated while hidden")');
  await visibility(false);
  await save({action: 'access', access: {mode: 'off'}});
  await visibility(true);
  await page.waitForSelector('.loading a');
  await save({action: 'access', access: {mode: 'scheduled',
    start: new Date(Date.now()-60000), end: new Date(Date.now()+3500)}});
  await page.reload();
  await page.waitForSelector('#ai');
  await visibility(false);
  await page.waitForSelector('.loading a', {state: 'attached'});
  await visibility(true);
  await page.waitForSelector('.loading a');
  assert.equal(await page.locator('#ai').count(), 0);
  await page.close();
}

async function check() {
  const url = process.env.GUIDE_URL;
  assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/docs$/);
  const key = process.env.GUIDE_KEY;
  delete process.env.GUIDE_KEY;
  delete process.env.ALGAMASK_DOCS_ADMIN_TOKEN;
  const executablePath = process.env.ALGAMASK_TEST_CHROMIUM;
  const browser = await chromium.launch(executablePath ? {executablePath} : {channel: 'chrome'});
  try {
    await visibilityChecks(browser, url);
    await recoveryChecks(browser, url);
    const page = await browser.newPage({reducedMotion: 'reduce'});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const action = name => page.click('[data-action="' + name + '"]');
    await page.goto(url + '?view=guide#ai');
    await page.reload();
    await page.waitForSelector('#ai');
    assert.ok(Math.abs((await page.locator('#ai').boundingBox()).y - 98) < 3);
    assert.equal(await page.locator('#architecture .route-map ol').count(), 2);
    assert.ok(await page.locator('#api details ul li').count() > 0);
    const artifacts = process.env.ALGAMASK_GUIDE_ARTIFACTS;
    if (artifacts) require('node:fs').mkdirSync(artifacts, {recursive:true});
    for (const width of widths) {
      if (artifacts && [390,1440].includes(width)) {
        await page.setViewportSize({width, height:960});
        for (const selector of ['.hero', '.route-map', '#analytics']) {
          await page.locator(selector).evaluate(el=>el.scrollIntoView({block:'start'}));
          await page.screenshot({path:artifacts+'/'+selector.slice(1)+'-'+width+'.png'});
        }
      }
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
    const sample = await page.evaluate(() => {
      const canvas = document.createElement('canvas');
      canvas.width = 960;
      canvas.height = 320;
      const context = canvas.getContext('2d');
      context.fillStyle = 'red';
      context.fillRect(0, 0, 960, 320);
      context.fillStyle = 'lime';
      context.fillRect(320, 0, 320, 320);
      return canvas.toDataURL().split(',')[1];
    });
    await page.setInputFiles('.person input[type=file]', {
      name: 'sample.png', mimeType: 'image/png', buffer: Buffer.from(sample, 'base64')
    });
    await page.waitForSelector('.person img');
    assert.equal(await page.locator('.person img').evaluate(img => img.naturalWidth), 320);
    assert.ok(await page.locator('.person img').evaluate(img => {
      const canvas = document.createElement('canvas');
      canvas.width = 320;
      const context = canvas.getContext('2d');
      context.drawImage(img, 0, 0);
      return [4, 315].every(x => context.getImageData(x, 10, 1, 1).data[1] > 240);
    }));
    const previous = await page.locator('.person img').getAttribute('src');
    await page.setInputFiles('.person input[type=file]', {
      name: 'replacement.png', mimeType: 'image/png', buffer: await page.screenshot()
    });
    await page.waitForFunction(src => document.querySelector('.person img').src !== src, previous);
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
    await page.fill('.team', 'Temporary test team');
    await page.fill('.name', 'Test ' + 'A'.repeat(90));
    await page.fill('.email', 'a'.repeat(60) + '@example.org');
    await page.fill('.contribution', 'Isolated QA');
    await action('member');
    await page.locator('.person [data-action=down]').first().click();
    assert.equal(await page.locator('.role').last().inputValue(), 'Test');
    await page.locator('.person [data-action=remove]').first().click();
    await page.setInputFiles('.person input[type=file]', {
      name: 'sample.png', mimeType: 'image/png', buffer: Buffer.from(sample, 'base64')
    });
    await page.waitForSelector('.person img');
    const photo = await page.locator('.person img').getAttribute('src');
    await action('draft');
    await page.waitForSelector('#message:has-text("Draft saved")');
    await page.selectOption('#mode', 'on');
    await action('access');
    await page.waitForSelector('#message:has-text("Access updated")');
    await action('defaults');
    await page.waitForSelector('#message:has-text("Draft refreshed")');
    assert.equal(await page.inputValue('.contribution'), 'Isolated QA');
    assert.equal(await page.locator('.person img').getAttribute('src'), photo);
    await privateTeamChecks(browser, url, photo);
    for (const id of [2, 3]) {
      await action('member');
      const member = page.locator('.person').last();
      await member.locator('.name').fill('QA ' + id);
      await member.locator('.email').fill('qa' + id + '@example.org');
      await member.locator('.role').fill('Reviewer');
    }
    await action('preview');
    await page.waitForSelector('#team .card');
    assert.equal(await page.locator('#team span.portrait').first().textContent(), 'Q2');
    for (const width of widths) {
      await page.setViewportSize({width, height: 840});
      const grid = await page.locator('#team .cards').evaluate(el => {
        const cards = [...el.children];
        return {
          columns: getComputedStyle(el).gridTemplateColumns.split(' ').length,
          gap: getComputedStyle(el).gap,
          fits: document.documentElement.scrollWidth === innerWidth &&
            cards.every(c => c.scrollWidth <= c.clientWidth),
          portraits: cards.every(c => {
            const image = c.querySelector('.portrait');
            return image.offsetWidth === 80 && image.offsetHeight === 80;
          }),
          sizes: new Set(cards.map(c => [c.offsetWidth, getComputedStyle(c.querySelector('h3')).font,
            getComputedStyle(c.querySelector('a')).font].join('|'))).size,
          heights: new Set(cards.filter(c => c.offsetTop === cards[0].offsetTop).map(c => c.offsetHeight)).size
        };
      });
      assert.deepEqual(grid, {columns: width <= 760 ? 1 : width <= 950 ? 2 : 3,
        gap: '12px', fits: true, portraits: true, sizes: 1, heights: 1}, 'Team preview ' + width);
    }
    await action('back');
    // Keep every fictional profile in the private editor. Exercise publication with a team label.
    for (let i = 0; i < 3; i++) await page.locator('.person [data-action=remove]').first().click();
    await action('publish');
    await page.waitForSelector('#message:has-text("Edition published")');
    const published = await (await fetch(url + '/data')).json();
    assert.deepEqual(published.page.people, []);
    assert.equal(published.page.team, 'Temporary test team');
    const reader = await browser.newPage();
    await reader.goto(url);
    await reader.waitForSelector('#team:has-text("Temporary test team")');
    const [teamFile] = await Promise.all([reader.waitForEvent('download'), reader.click('[data-action=markdown]')]);
    assert.ok((await fs.readFile(await teamFile.path(), 'utf8')).includes('Temporary test team'));
    await reader.close();
    await action('restore');
    await page.waitForSelector('#message:has-text("Edition restored")');
    assert.notEqual((await (await fetch(url + '/data')).json()).page.team, 'Temporary test team');
    await action('logout');
    await page.waitForSelector('#key');
    assert.deepEqual(errors, []);
    await accessChecks(browser, url, key);
  } finally {
    await browser.close();
  }
}

check().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
