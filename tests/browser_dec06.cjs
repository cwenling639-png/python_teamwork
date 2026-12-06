// 本次两模块的真实浏览器验收。TEST_URL须指向使用测试数据库的本地服务。
const {chromium} = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({headless:true,
    ...(process.env.EDGE_EXECUTABLE ? {executablePath:process.env.EDGE_EXECUTABLE} : {channel:'msedge'})});
  const page = await browser.newPage({viewport:{width:1024,height:600},hasTouch:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  fs.mkdirSync('test-results',{recursive:true});
  try {
    await page.goto(process.env.TEST_URL || 'http://127.0.0.1:8503');
    await page.getByRole('radiogroup', {name:'探索导航'}).getByText('兴趣探索',{exact:true}).click();
    const f=page.frameLocator('iframe[title="game.startrack_games"]');
    await f.locator('#start').waitFor();
    for(const level of ['轻松','进阶','挑战']) {
      for(const game of ['color','shape','tidy','memory']) {
        await f.locator(`[data-game="${game}"]`).click();
        await f.locator('#difficulty').selectOption(level);
        await f.locator('#start').click();
        assert.equal(await f.locator('body').evaluate(el=>el.scrollWidth>innerWidth+1),false);
        if(game==='shape') {
          await f.locator('[data-pattern]').first().waitFor();
          const wrong=await f.locator('body').evaluate(()=>{const q=state.current.board.rounds[0];return q.options.find(n=>n!==q.answer)});
          await f.locator(`[data-pattern="${wrong}"]`).click();
          assert.equal(await f.locator('body').evaluate(()=>state.current.progress),0);
          if(level==='挑战') {
            await f.locator('.pattern-board').scrollIntoViewIfNeeded();
            await page.screenshot({path:'test-results/dec06-pattern.png'});
          }
          while(await f.locator('[data-pattern]').count()) {
            const answer=await f.locator('body').evaluate(()=>state.current.board.rounds[state.current.board.index].answer);
            await f.locator(`[data-pattern="${answer}"]`).click();
            if(await f.locator('#next-pattern').count()) await f.locator('#next-pattern').click();
          }
        } else if(game==='memory') {
          if(level==='轻松') {
            assert.equal(await f.locator('[data-card]:enabled').count(),0);
            await f.locator('#memory-ready').click();
          }
          const pairs=await f.locator('body').evaluate(()=>{
            const cards=state.current.board.cards;
            return [...new Set(cards.map(c=>c.pair))].map(p=>cards.flatMap((c,i)=>c.pair===p?[i]:[]));
          });
          for(const pair of pairs) for(const i of pair) await f.locator(`[data-card="${i}"]`).click();
        } else {
          await f.locator('[data-item]').waitFor();
          const wrong=await f.locator('body').evaluate(()=>{const b=state.current.board,i=b.items.find(i=>i.id===b.selected);return b.targets.find(t=>t.id!==A.targetId(i)).id});
          await f.locator(`[data-target="${wrong}"]`).click();
          assert.equal(await f.locator('body').evaluate(()=>state.current.progress),0);
          if(level==='挑战') {
            await f.locator('.compact-matching').scrollIntoViewIfNeeded();
            await page.screenshot({path:`test-results/dec06-small-${game}.png`});
          }
          while(await f.locator('[data-item]').count()) {
            const target=await f.locator('body').evaluate(()=>{const b=state.current.board;return A.targetId(b.items.find(i=>i.id===b.selected))});
            await f.locator(`[data-target="${target}"]`).tap();
          }
        }
        await f.getByRole('heading',{name:'完成这一站啦'}).waitFor();
        assert.equal(await f.locator('body').evaluate(()=>state.current.progress===state.current.total),true);
        console.log(`PASS ${game} ${level}`);
      }
    }
    // 原有图形玩法也可单击完成；一次短距离拖动仍然有效。
    await f.locator('[data-game="shape"]').click();
    await f.locator('#play-mode').selectOption('classic');
    await f.locator('#start').click();
    const id=await f.locator('[data-item]').getAttribute('data-item');
    await f.locator('[data-item]').dragTo(f.locator(`[data-target="${id}"]`));
    assert.equal(await f.locator('body').evaluate(()=>state.current.progress),1);
    while(await f.locator('[data-item]').count()) {
      const next=await f.locator('[data-item]').getAttribute('data-item');
      await f.locator(`[data-target="${next}"]`).click();
    }
    // 小屏仍可滚动，且目标不要求拖动跨屏。390px下触摸完整完成一局。
    await page.setViewportSize({width:390,height:844});
    await f.locator('[data-game="color"]').click();
    await f.locator('#start').click();
    assert.equal(await f.locator('body').evaluate(el=>el.scrollWidth>innerWidth+1),false);
    while(await f.locator('[data-item]').count()) {
      const next=await f.locator('[data-item]').getAttribute('data-item');
      await f.locator(`[data-target="${next}"]`).tap();
    }
    await page.screenshot({path:'test-results/dec06-phone-complete.png'});
    await page.setViewportSize({width:1280,height:800});
    await page.getByRole('radiogroup', {name:'探索导航'}).getByText('心情星球',{exact:true}).click();
    const notebook='浏览器验收-'+Date.now();
    await page.getByRole('textbox',{name:'我的记录本',exact:true}).fill(notebook);
    await page.getByRole('textbox',{name:'我的记录本',exact:true}).press('Tab');
    await page.getByText('周围有声音',{exact:true}).click();
    await page.getByText('周围传来了说话声或音乐声。',{exact:true}).waitFor();
    await page.getByRole('button',{name:'小雨 · 难过',exact:true}).click();
    await page.locator('.weather-label').filter({hasText:'小雨 · 难过'}).waitFor();
    await page.getByRole('button',{name:'想安静一点',exact:true}).click();
    await page.locator('.expression-card').filter({hasText:'我想让周围安静一点'}).waitFor();
    await page.getByRole('button',{name:'需要帮助',exact:true}).click();
    await page.locator('.expression-card').filter({hasText:'我需要一点帮助'}).waitFor();
    await page.getByRole('textbox',{name:'还有想说的话吗？（可不填）'}).fill('我想在安静的地方坐一会儿。');
    await page.getByRole('textbox',{name:'还有想说的话吗？（可不填）'}).press('Tab');
    await page.locator('.expression-card').filter({hasText:'我想在安静的地方坐一会儿。'}).waitFor();
    await page.getByRole('button',{name:'保存这次心情',exact:true}).click();
    await page.getByRole('button',{name:'已保存',exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'已保存',exact:true}).isDisabled(),true);
    await page.locator('.expression-card').scrollIntoViewIfNeeded();
    await page.screenshot({path:'test-results/dec06-expression.png'});
    await page.reload();
    await page.getByRole('radiogroup', {name:'探索导航'}).getByText('心情星球',{exact:true}).click();
    await page.getByRole('textbox',{name:'我的记录本',exact:true}).fill(notebook);
    await page.getByRole('textbox',{name:'我的记录本',exact:true}).press('Tab');
    await page.getByRole('tab',{name:'心情足迹',exact:true}).click();
    const historyText=page.getByText(/^我现在觉得难过.*我想在安静的地方坐一会儿。$/);
    await historyText.waitFor();
    const downloadPromise=page.waitForEvent('download');
    await page.getByRole('button',{name:'下载当前筛选记录 CSV',exact:true}).click();
    const download=await downloadPromise;
    await download.saveAs('test-results/dec06-emotion.csv');
    assert(fs.readFileSync('test-results/dec06-emotion.csv','utf8').includes('想安静一点'));
    await historyText.scrollIntoViewIfNeeded();
    await page.screenshot({path:'test-results/dec06-history.png'});
    assert.equal(await page.locator('[data-testid="stException"]').count(),0);
    assert.deepEqual(errors,[]);
    console.log('PASS: 12 game/difficulty combinations, classic shape drag, 390px touch, emotion multi-needs, persistence and CSV.');
  } catch(e) {
    await page.screenshot({path:'test-results/dec06-failure.png'});
    throw e;
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
