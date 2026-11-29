// 真实鼠标/触摸；测量 DOM 中色块的位移，不用 gestureOptions 推导预期方向。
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
      width: 1200,
      height: 1100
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
    await page.evaluate(() => {
      window.pointerLog = [];
      for (const event of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) document.addEventListener(event, e => window.pointerLog.push([event, e.clientX, e.clientY, e.isPrimary, e.button, e.target.id]));
    });
    let cases = 0,
      moving = 0;
    const cdp = await page.context().newCDPSession(page);
    for (const view of [
        [-24, -32],
        [156, -32],
        [205, 148],
        [-65, -25],
        [65, -25],
        [25, 85]
      ]) {
      await page.evaluate(view => {
        viewBasis = null;
        [viewX, viewY] = view;
        state.current.board = {
          board: E.cube(),
          history: []
        };
        state.current.status = 'playing';
        render();
      }, view);
      await page.locator('.cube-stage').scrollIntoViewIfNeeded();
      const candidates = await page.evaluate(() => [...document.querySelectorAll('.sticker')].flatMap(el => {
        const probe = document.createElement('i');
        probe.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0;pointer-events:none';
        el.append(probe);
        const p = probe.getBoundingClientRect();
        probe.remove();
        const picked = document.elementFromPoint(p.x, p.y)?.closest('[data-sticker]');
        return picked === el ? [{
          id: Number(el.dataset.sticker),
          x: p.x,
          y: p.y
        }] : [];
      }));
      for (const p of candidates)
        for (const [dx, dy] of [
            [18, 0],
            [-18, 0],
            [0, 18],
            [0, -18]
          ]) {
          await page.evaluate(id => {
            const probe = document.createElement('i');
            probe.id = 'motion-probe';
            probe.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0;pointer-events:none';
            document.getElementById('sticker-' + id).append(probe);
          }, p.id);
          const touch = cases % 2 === 0;
          if (touch) {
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
                x: p.x + dx,
                y: p.y + dy
              }]
            });
          } else {
            await page.mouse.move(p.x, p.y);
            await page.mouse.down();
            await page.mouse.move(p.x + dx, p.y + dy);
          }
          const result = await page.evaluate(() => {
            const r = document.getElementById('motion-probe').getBoundingClientRect();
            return {
              x: r.x,
              y: r.y,
              preview: !!document.querySelector('.turn-layer'),
              events: window.pointerLog.slice(-4)
            };
          });
          if (result.preview) {
            moving++;
            assert((result.x - p.x) * dx + (result.y - p.y) * dy > 0, '色块反向移动 ' + JSON.stringify({
              view,
              p,
              dx,
              dy,
              result
            }));
          }
          if (touch) await cdp.send('Input.dispatchTouchEvent', {
            type: 'touchCancel',
            touchPoints: []
          });
          else {
            await page.evaluate(() => cancelCubeGesture());
            await page.mouse.up();
          }
          await page.locator('#motion-probe').evaluate(el => el.remove());
          cases++;
        }
    }
    assert(moving > 350);
    // 松手后的真实 90° 转层，以及空白处观察旋转，也必须沿屏幕方向。
    for (const view of [
        [156, -32],
        [205, 148],
        [-24, -32],
        [65, -25],
        [25, 85]
      ])
      for (const dir of [-1, 1]) {
        const point = await page.evaluate(view => {
          [viewX, viewY] = view;
          viewBasis = null;
          state.current.board = {
            board: E.cube(),
            history: []
          };
          state.current.status = 'playing';
          render();
          document.querySelector('.cube-stage').scrollIntoView({
            block: 'center'
          });
          const stage = document.querySelector('.cube-stage').getBoundingClientRect();
          const points = [4, 13, 22, 31, 40, 49].flatMap(id => {
            const el = document.getElementById('sticker-' + id),
              probe = document.createElement('i');
            probe.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0';
            el.append(probe);
            const p = probe.getBoundingClientRect();
            probe.remove();
            return document.elementFromPoint(p.x, p.y)?.closest('[data-sticker]') === el ? [{
              id,
              x: p.x,
              y: p.y,
              d: Math.hypot(p.x - stage.x - stage.width / 2, p.y - stage.y - stage.height / 2)
            }] : [];
          }).sort((a, b) => a.d - b.d);
          return points[0];
        }, view);
        await page.mouse.move(point.x, point.y);
        await page.mouse.down();
        await page.mouse.move(point.x + dir * 65, point.y, {
          steps: 7
        });
        await page.mouse.up();
        await page.waitForFunction(() => !busy);
        const end = await page.evaluate(id => {
          const el = document.getElementById('sticker-' + id),
            p = document.createElement('i');
          p.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0';
          el.append(p);
          const r = p.getBoundingClientRect();
          p.remove();
          return r.x;
        }, point.id);
        assert((end - point.x) * dir > 0, '松手后转层方向反向 ' + JSON.stringify({
          view,
          dir,
          point,
          end
        }));
        // 在同一黄面/其他朝向上，背景拖动使用相机坐标旋转。
        await page.evaluate(view => {
          [viewX, viewY] = view;
          viewBasis = null;
          state.current.board = {
            board: E.cube(),
            history: []
          };
          render();
        }, view);
        const stage = await page.locator('.cube-stage').boundingBox();
        await page.mouse.move(stage.x + 8, stage.y + 8);
        await page.mouse.down();
        await page.mouse.move(stage.x + 8 + dir * 24, stage.y + 8);
        await page.mouse.up();
        const orbit = await page.evaluate(id => {
          const el = document.getElementById('sticker-' + id),
            p = document.createElement('i');
          p.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0';
          el.append(p);
          const r = p.getBoundingClientRect();
          p.remove();
          return r.x;
        }, point.id);
        assert((orbit - point.x) * dir > 0, '观察旋转反向');
      }
    // 无历史状态也能提示；完整公式结束后不会自动演示下一组。
    await page.evaluate(() => {
      viewBasis = null;
      viewX = 156;
      viewY = -32;
      state.current.board = {
        board: E.scramble(20).board,
        history: []
      };
      delete state.current.tutor;
      render();
    });
    await page.locator('#hint').click();
    await page.waitForFunction(() => !planning);
    assert(await page.locator('.formula-card.current').count() === 1);
    assert.equal(await page.locator('.lesson-stages > li').count(), 7);
    assert.equal(await page.evaluate(() => viewX), 156); // 提示不改变用户当前观察角。
    await page.locator('#teaching-view').click();
    const diagram = await page.evaluate(() => {
      const b = state.current.board.board,
        center = color => b.find(s => s.face === color && s.p.filter(Boolean).length === 1);
      const yellow = center('D'),
        p = E.projectPoint(yellow.p.map(v => v * 93), viewX, viewY, viewBasis);
      const el = document.getElementById('sticker-' + yellow.id),
        probe = document.createElement('i');
      probe.style.cssText = 'position:absolute;left:50%;top:50%;width:0;height:0';
      el.append(probe);
      const r = probe.getBoundingClientRect(),
        stage = document.querySelector('.cube-stage').getBoundingClientRect();
      probe.remove();
      return {
        expected: p,
        actual: [r.x - stage.x - stage.width / 2, r.y - stage.y - stage.height / 2]
      };
    });
    assert(diagram.actual.every((v, i) => Math.abs(v - diagram.expected[i]) < .1));
    await page.emulateMedia({
      reducedMotion: 'reduce'
    });
    const expected = await page.evaluate(() => T.apply(state.current.board.board, state.current.tutor.plan[0].moves));
    await page.locator('#demo-formula').click();
    await page.waitForFunction(() => !formulaPlaying, {}, {
      timeout: 20000
    });
    assert.equal(JSON.stringify(await page.evaluate(() => state.current.board.board)), JSON.stringify(expected));
    assert.equal(await page.evaluate(() => state.current.tutor.index), 0);
    // 下一组可以停止、继续；偏离公式后取消旧计划，从当前状态重算。
    await page.evaluate(() => {
      const basis = T.frame(E.cube()),
        seq = T.parse("F R U R' U' F'").map(m => T.physical(m, basis));
      state.current.board = {
        board: T.apply(E.cube(), seq.reverse().map(E.inverse)),
        history: []
      };
      delete state.current.tutor;
      state.current.hint_level = 0;
      hintIds = [];
      render();
    });
    await page.locator('#hint').click();
    await page.waitForFunction(() => !planning);
    await page.locator('#demo-formula').click();
    await page.locator('#stop-demo').click();
    await page.waitForFunction(() => !formulaPlaying);
    assert(await page.evaluate(() => state.current.tutor.step < state.current.tutor.plan[state.current.tutor.index].moves.length));
    await page.evaluate(async () => {
      const m = nextMove();
      await turn(E.inverse(m));
    });
    assert(await page.evaluate(() => !state.current.tutor));
    await page.locator('#hint').click();
    await page.waitForFunction(() => !planning);
    assert(await page.evaluate(() => !!nextMove()));
    fs.mkdirSync('test-results', {
      recursive: true
    });
    await page.screenshot({
      path: 'test-results/cube-lesson-desktop.png',
      fullPage: true
    });
    await page.setViewportSize({
      width: 390,
      height: 1000
    });
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({
      path: 'test-results/cube-lesson-mobile.png',
      fullPage: true
    });
    assert.deepEqual(errors, []);
    console.log(`PASS ${moving}/${cases} 次拖动触发实际 DOM 位移检查（其余为近垂直轨迹的小幅输入）（鼠标+触摸，六种朝向），状态提示、公式演示、停止、偏离重算、教学拿法、窄屏布局。`);
  } finally {
    await browser.close();
  }
})().catch(e => {
  console.error(e);
  process.exitCode = 1;
});
