// 可选真实浏览器验收。安装 playwright 后：node tests/browser_smoke.cjs
const {
  chromium
} = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({
    ...(process.env.EDGE_EXECUTABLE ? {executablePath: process.env.EDGE_EXECUTABLE} : {channel: 'msedge'}),
    headless: true
  });
  const page = await browser.newPage({
    viewport: {
      width: 1280,
      height: 1000
    },
    reducedMotion: 'reduce'
  });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  try {
    await page.goto(process.env.TEST_URL || 'http://127.0.0.1:8501');
    await page.getByRole('radiogroup', {name:'探索导航'}).getByText('兴趣探索', {
      exact: true
    }).click();
    const f = page.frameLocator('iframe[title="game.startrack_games"]');
    await f.locator('#start').waitFor();
    fs.mkdirSync('test-results', {
      recursive: true
    });
    await page.screenshot({
      path: 'test-results/01-games.png',
      fullPage: true
    });
    await f.locator('#start').click();
    await f.locator('.sticker').first().waitFor();
    assert.equal(await f.locator('.sticker').count(), 54);
    await page.screenshot({
      path: 'test-results/02-cube.png',
      fullPage: true
    });
    // 手动转中层后，用当前状态的层先法公式还原本局。
    assert.equal(await f.locator('#layer, #axis').count(), 0);
    const centerId = await f.locator('body').evaluate(() => state.current.board.board.find(s => s.p.join(',') === '0,0,1' && s.n[2] === 1).id);
    const center = await f.locator(`#sticker-${centerId}`).boundingBox();
    await page.mouse.move(center.x + center.width / 2, center.y + center.height / 2);
    await page.mouse.down();
    await page.mouse.move(center.x + center.width / 2 + 70, center.y + center.height / 2, {
      steps: 6
    });
    await page.mouse.up();
    for (let i = 0; i < 60 && await f.locator('#hint').count(); i++) {
      await f.locator('#hint').click();
      await f.locator('#demo-formula').waitFor();
      await f.locator('#demo-formula').click();
      await f.locator('body').evaluate(() => new Promise(resolve => {
        const done = () => formulaPlaying ? setTimeout(done,50) : resolve();done();
      }));
    }
    await f.getByRole('heading', {
      name: '完成这一站啦'
    }).waitFor();
    // 单张待配卡与相邻目标：错配可纠正，分类目标可重复接收。
    for (const game of ['color', 'shape', 'tidy']) {
      await f.locator(`[data-game="${game}"]`).click();
      if (game === 'shape') await f.locator('#play-mode').selectOption('classic');
      await f.locator('#start').click();
      const info = await f.locator('body').evaluate(() => {
        const b=state.current.board, item=b.items.find(i=>i.id===b.selected);
        return {wrong:b.targets.find(t=>t.id!==A.targetId(item)).id};
      });
      await f.locator(`[data-target="${info.wrong}"]`).click();
      await f.getByText('没关系，换一个位置试试。',{exact:true}).waitFor();
      while (await f.locator('.current-item').count()) {
        const answer = await f.locator('body').evaluate(() => {
          const b=state.current.board;return A.targetId(b.items.find(i=>i.id===b.selected));
        });
        if (game === 'tidy') await f.locator('[data-item]').dragTo(f.locator(`[data-target="${answer}"]`));
        else await f.locator(`[data-target="${answer}"]`).click();
      }
      await f.getByRole('heading',{name:'完成这一站啦'}).waitFor();
    }
    // 记忆翻牌用真实 UI 收集图案；检查错配后盖回及完成判定。
    await f.locator('[data-game="memory"]').click();
    await f.locator('#start').click();
    await f.locator('#memory-ready').click();
    const icons = [];
    for (let i = 0; i < 6; i += 2) {
      await f.locator(`[data-card="${i}"]`).click();
      icons[i] = await f.locator(`[data-card="${i}"]`).innerText();
      await f.locator(`[data-card="${i+1}"]`).click();
      if (await f.getByRole('heading', {
          name: '完成这一站啦'
        }).count()) break;
      icons[i + 1] = await f.locator(`[data-card="${i+1}"]`).innerText();
      if (await f.locator('#cover').count()) await f.locator('#cover').click();
    }
    for (const icon of new Set(icons)) {
      const indices = icons.map((v, i) => v === icon ? i : -1).filter(i => i >= 0);
      for (const id of indices) {
        const card = f.locator(`[data-card="${id}"]`);
        if (await card.count() && !await card.isDisabled()) await card.click();
      }
    }
    await f.getByRole('heading', {
      name: '完成这一站啦'
    }).waitFor();
    // 暂停时计时稳定；切主导航必须结束且不能被旧组件消息复活。
    await f.locator('[data-game="color"]').click();
    await f.locator('#start').click();
    await f.locator('#pause').click();
    await f.getByRole('heading', {
      name: '休息一下，没关系'
    }).waitFor();
    await f.locator('#resume').click();
    // 等待 Streamlit 确认已接收这一局状态，再触发主导航；避免测试抢在消息到达前卸载 iframe。
    await f.locator('body').evaluate(() => new Promise((resolve,reject) => {
      const started=Date.now();
      const done=()=>acknowledgedRevision>=state.revision?resolve():Date.now()-started>10000?reject(Error('状态同步超时')):setTimeout(done,50);
      done();
    }));
    await page.getByText('首页', {
      exact: true
    }).click();
    await page.getByText('今天，想探索什么？', {
      exact: true
    }).waitFor();
    await page.getByRole('radiogroup', {name:'探索导航'}).getByText('兴趣探索', {
      exact: true
    }).click();
    await f.getByRole('heading', {
      name: '这一局已经结束'
    }).waitFor();
    await page.getByText('查看与导出游戏记录', {
      exact: true
    }).click();
    await page.getByRole('button', {
      name: '下载游戏记录 CSV'
    }).waitFor();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', {
      name: '下载游戏记录 CSV'
    }).click();
    const download = await downloadPromise;
    await download.saveAs('test-results/records.csv');
    assert(fs.readFileSync('test-results/records.csv', 'utf8').includes('已完成'));
    await page.screenshot({
      path: 'test-results/03-records.png',
      fullPage: true
    });
    // 手机窄屏没有横向溢出。
    await page.setViewportSize({
      width: 390,
      height: 844
    });
    await f.locator('[data-game="cube"]').click();
    await f.locator('#start').click();
    const overflow = await f.locator('body').evaluate(el => el.scrollWidth > window.innerWidth + 1);
    assert(!overflow);
    await page.screenshot({
      path: 'test-results/04-mobile.png',
      fullPage: true
    });
    await f.locator('#exit').click();
    assert.deepEqual(errors, []);
    console.log('PASS: cube solve, all four games, wrong matches, drag/drop, pause, navigation exit, CSV, mobile layout; no page errors.');
  } catch (error) {
    await page.screenshot({
      path: 'test-results/failure.png',
      fullPage: true
    });
    console.log(await page.locator('body').innerText());
    console.log('Frames:', page.frames().map(f => f.url()));
    throw error;
  } finally {
    await browser.close();
  }
})().catch(e => {
  console.error(e);
  process.exitCode = 1;
});
