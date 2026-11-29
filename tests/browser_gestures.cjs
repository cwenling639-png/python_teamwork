// 独立的浏览器交互测试；不写入正式数据库。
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
    channel: 'msedge',
    headless: true
  });
  const page = await browser.newPage({
    viewport: {
      width: 1000,
      height: 1200
    },
    hasTouch: true
  });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const cdp = await page.context().newCDPSession(page);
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
    async function prepare(normal, position, view, axis, direction) {
      return page.evaluate(({
        normal,
        position,
        view,
        axis,
        direction
      }) => {
        state.current.status = 'playing';
        state.current.moves = 0;
        state.current.board = {
          board: E.cube(),
          history: []
        };
        state.current.hint_level = 0;
        hintIds = [];
        [viewX, viewY] = view;
        render();
        const s = state.current.board.board.find(s => s.n.join(',') === normal.join(',') && s.p.join(',') === position.join(','));
        const target = document.getElementById('sticker-' + s.id);
        target.scrollIntoView({
          block: 'center'
        });
        const stage = document.querySelector('.cube-stage').getBoundingClientRect();
        const point = E.projectPoint(s.p.map((p, i) => p * 62 + s.n[i] * 31), viewX, viewY);
        const x = stage.x + stage.width / 2 + point[0],
          y = stage.y + stage.height / 2 + point[1];
        const picked = document.elementFromPoint(x, y).closest('[data-sticker]');
        if (!picked || Number(picked.dataset.sticker) !== s.id) throw Error('测试落点没有命中预期色块');
        const option = E.gestureOptions(s, viewX, viewY).find(m => m.axis === axis);
        return {
          x,
          y,
          dx: option.screen[0] * 80 * direction,
          dy: option.screen[1] * 80 * direction,
          expected: E.rotate(E.cube(), {
            axis,
            layer: s.p[axis],
            dir: direction
          })
        };
      }, {
        normal,
        position,
        view,
        axis,
        direction
      });
    }
    async function mouseDrag(p, back = false) {
      await page.mouse.move(p.x, p.y);
      await page.mouse.down();
      await page.mouse.move(p.x + p.dx, p.y + p.dy, {
        steps: 8
      });
      if (back) await page.mouse.move(p.x, p.y, {
        steps: 5
      });
      await page.mouse.up();
      await page.waitForFunction(() => !busy);
    }
    async function check(p) {
      const result = await page.evaluate(() => ({
        board: state.current.board.board,
        moves: state.current.moves
      }));
      assert.equal(result.moves, 1);
      assert.equal(JSON.stringify(result.board), JSON.stringify(p.expected));
    }
    // 鼠标：正面行列覆盖 x/y 轴，右侧面覆盖 z 轴，九层两个方向。
    let cases = 0;
    for (const axis of [0, 1, 2])
      for (const layer of [-1, 0, 1])
        for (const direction of [-1, 1]) {
          const normal = axis === 2 ? [1, 0, 0] : [0, 0, 1];
          const position = axis === 2 ? [1, 0, layer] : axis === 0 ? [layer, 0, 1] : [0, layer, 1];
          const p = await prepare(normal, position, [-24, -32], axis, direction);
          await mouseDrag(p);
          await check(p);
          cases++;
        }
    // 换到背面、左面、顶面后，仍按眼前的方向转动。
    for (const [normal, position, view, axis] of [
        [
          [0, 0, -1],
          [0, 0, -1],
          [-24, 155], 1
        ],
        [
          [-1, 0, 0],
          [-1, 0, 0],
          [-20, 65], 2
        ],
        [
          [0, 1, 0],
          [0, 1, 0],
          [-65, -25], 0
        ],
        [
          [0, -1, 0],
          [0, -1, 0],
          [65, -25], 2
        ],
      ])
      for (const direction of [-1, 1]) {
        const p = await prepare(normal, position, view, axis, direction);
        await mouseDrag(p);
        await check(p);
        cases++;
      }
    // 触屏使用 Chromium 的真实触摸输入链路，不手动伪造 pointer 事件。
    await page.setViewportSize({
      width: 390,
      height: 1000
    });
    for (const [axis, direction] of [
        [0, 1],
        [0, -1],
        [1, 1],
        [1, -1],
        [2, 1],
        [2, -1]
      ]) {
      const normal = axis === 2 ? [1, 0, 0] : [0, 0, 1],
        position = normal;
      const p = await prepare(normal, position, [-24, -32], axis, direction);
      await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchStart',
        touchPoints: [{
          x: p.x,
          y: p.y
        }]
      });
      for (let step = 1; step <= 6; step++) await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchMove',
        touchPoints: [{
          x: p.x + p.dx * step / 6,
          y: p.y + p.dy * step / 6
        }]
      });
      await cdp.send('Input.dispatchTouchEvent', {
        type: 'touchEnd',
        touchPoints: []
      });
      await page.waitForFunction(() => !busy);
      await check(p);
      cases++;
    }
    const p = await prepare([0, 0, 1], [0, 0, 1], [-24, -32], 1, 1);
    await mouseDrag({
      ...p,
      dx: 4,
      dy: 3
    });
    assert.equal(await page.evaluate(() => state.current.moves), 0);
    await mouseDrag(p, true);
    assert.equal(await page.evaluate(() => state.current.moves), 0);
    // 触摸中断要恢复原层，不能留下半转画面或误记一步。
    await cdp.send('Input.dispatchTouchEvent', {
      type: 'touchStart',
      touchPoints: [{
        x: p.x,
        y: p.y
      }]
    });
    await cdp.send('Input.dispatchTouchEvent', {
      type: 'touchMove',
      touchPoints: [{
        x: p.x + p.dx / 2,
        y: p.y + p.dy / 2
      }]
    });
    await cdp.send('Input.dispatchTouchEvent', {
      type: 'touchCancel',
      touchPoints: []
    });
    assert.equal(await page.evaluate(() => state.current.moves), 0);
    assert.equal(await page.locator('.turn-layer').count(), 0);
    const stage = await page.locator('.cube-stage').boundingBox();
    const before = await page.evaluate(() => [viewX, viewY, viewBasis]);
    await mouseDrag({
      x: stage.x + 12,
      y: stage.y + 12,
      dx: 40,
      dy: 20
    });
    assert.notDeepEqual(await page.evaluate(() => [viewX, viewY, viewBasis]), before);
    assert.equal(await page.evaluate(() => state.current.moves), 0);
    assert.equal(await page.locator('#axis,#layer').count(), 0);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    // 截取有方向箭头的提示，便于检查窄屏与操作说明。
    await page.evaluate(() => {state.current.board={board:E.scramble(5).board,history:[]};viewBasis=null;render();});
    await page.locator('#hint').click();await page.waitForFunction(()=>!planning);
    assert(await page.locator('.sticker-arrow').count() > 0);
    fs.mkdirSync('test-results', {
      recursive: true
    });
    await page.screenshot({
      path: 'test-results/gesture-mobile.png',
      fullPage: true
    });
    await page.setViewportSize({
      width: 1000,
      height: 1200
    });
    await page.locator('#view-reset').click();
    await page.screenshot({
      path: 'test-results/gesture-desktop.png',
      fullPage: true
    });
    assert.deepEqual(errors, []);
    console.log(`PASS: ${cases} mouse/touch directions, nine layers, rotated views, short drag, drag-back, touch cancellation, orbit, hints, mobile layout.`);
  } finally {
    await browser.close();
  }
})().catch(e => {
  console.error(e);
  process.exitCode = 1;
});
