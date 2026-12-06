// 验证完整翻转、无字色块、首步方向提示与大幅配对插图；不写正式数据库。
const {
  chromium
} = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');
const {
  pathToFileURL
} = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({
    ...(process.env.EDGE_EXECUTABLE ? {executablePath: process.env.EDGE_EXECUTABLE} : {channel: 'msedge'}),
    headless: true
  });
  const page = await browser.newPage({
    viewport: {
      width: 1000,
      height: 1400
    },
    hasTouch: true
  });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  try {
    await page.goto(pathToFileURL(path.resolve('game_frontend/index.html')).href);
    await page.evaluate(() => window.postMessage({
      type: 'streamlit:render',
      args: {
        saved_state: {
          version: 1,
          current: null,
          history: []
        }
      }
    }, '*'));
    await page.locator('#start').click();
    assert((await page.locator('.sticker').allTextContents()).every(t => t === ''));
    const original = await page.evaluate(() => E.projectPoint([20,40,60],viewX,viewY,viewBasis));
    for (let i = 0; i < 4; i++) {
      const s = await page.locator('.cube-stage').boundingBox();
      await page.mouse.move(s.x + 8, s.y + 20);
      await page.mouse.down();
      await page.mouse.move(s.x + 8, s.y + 220, {
        steps: 8
      });
      await page.mouse.up();
    }
    assert.notDeepEqual(await page.evaluate(()=>E.projectPoint([20,40,60],viewX,viewY,viewBasis)),original);
    // 触摸继续翻转400度，越过黄面和白面时都不会锁住。
    const cdp = await page.context().newCDPSession(page);
    for (let i = 0; i < 4; i++) {
      const s = await page.locator('.cube-stage').boundingBox();
      await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchStart',
        touchPoints: [{
          x: s.x + 8,
          y: s.y + 220
        }]
      });
      for (let j = 1; j <= 8; j++) await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchMove',
        touchPoints: [{
          x: s.x + 8,
          y: s.y + 220 - j * 25
        }]
      });
      await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchEnd',
        touchPoints: []
      });
    }
    assert((await page.evaluate(()=>E.projectPoint([20,40,60],viewX,viewY,viewBasis))).every((v,i)=>Math.abs(v-original[i])<1e-6));
    assert.equal(await page.evaluate(() => state.current.moves), 0);
    // 层先法提示不擅自改观察角度，整组图解展示当前局面。
    await page.evaluate(()=>{state.current.board={board:E.scramble(6).board,history:[]};viewX=-24;viewY=-32;viewBasis=null;render();});
    await page.locator('#hint').click();await page.waitForFunction(()=>!planning);
    assert.equal(await page.locator('.lesson-stages > li').count(),7);
    assert(await page.locator('.formula-card.current').count()>0);
    fs.mkdirSync('test-results',{recursive:true});
    await page.screenshot({path:'test-results/ux-cube.png',fullPage:true});
    // 三种配对的图片、标签、目标和已完成状态都要保留大幅显示。
    for (const game of ['color', 'shape', 'tidy']) {
      await page.locator(`[data-game="${game}"]`).click();
      if (game === 'shape') await page.locator('#play-mode').selectOption('classic');
      await page.locator('#start').click();
      assert.equal(await page.locator('.item svg').count(), 1);
      assert.equal(await page.locator('.target svg').count(), game === 'tidy' ? 2 : 3);
      for (const svg of await page.locator('.card-illustration').all()) {
        const box = await svg.boundingBox();
        assert(box.width >= 90 && box.height >= 90);
      }
      await page.screenshot({
        path: `test-results/ux-${game}.png`,
        fullPage: true
      });
      const answer = await page.evaluate(() => A.targetId(state.current.board.items.find(i=>i.id===state.current.board.selected)));
      const wrong = await page.evaluate(answer => state.current.board.targets.find(t=>t.id!==answer).id,answer);
      await page.locator(`[data-target="${wrong}"]`).click();
      await page.getByText('没关系，换一个位置试试。',{exact:true}).waitFor();
      assert.equal(await page.evaluate(() => state.current.progress), 0);
      await page.locator(`[data-target="${answer}"]`).click();
      assert.equal(await page.evaluate(() => state.current.progress), 1);
      assert.equal(await page.locator('[data-choose-item]:disabled').count(), 1);
      await page.setViewportSize({
        width: 390,
        height: 1000
      });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      const box = await page.locator('.card-illustration').first().boundingBox();
      assert(box.width >= 80);
      await page.screenshot({
        path: `test-results/ux-${game}-mobile.png`,
        fullPage: true
      });
      await page.setViewportSize({
        width: 1000,
        height: 1400
      });
    }
    const gallery = await page.evaluate(() => ['color', 'shape', 'tidy'].map(game =>
      `<h2>${GAMES[game][1]}</h2><div class="gallery">` + E.matching(game, 6).items.flatMap(item => [false, true].map(target =>
        `<div>${GameArt.render(game,item,target)}<p>${GameArt.label(game,item,target)}</p></div>`)).join('') + '</div>').join(''));
    await page.setViewportSize({
      width: 1200,
      height: 1400
    });
    await page.setContent(`<style>body{margin:20px;font:18px 'Microsoft YaHei',sans-serif;background:#fafbf6;color:#294b40}.gallery{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}.gallery>div{background:white;border:1px solid #d7dfd4;border-radius:12px;text-align:center;padding:8px}.card-illustration{width:130px;height:130px}p{margin:4px}h2{font-size:20px;margin:18px 0 10px}</style>${gallery}`);
    await page.screenshot({
      path: 'test-results/all-illustrations.png',
      fullPage: true
    });
    assert.deepEqual(errors, []);
    console.log('PASS: mouse/touch continuous 400-degree orbit, blank stickers, state-based formula illustrations, large concrete illustrations, readable matched cards, mobile layout.');
  } finally {
    await browser.close();
  }
})().catch(e => {
  console.error(e);
  process.exitCode = 1;
});
