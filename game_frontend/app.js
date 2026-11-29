/* 沈研：Streamlit 自定义组件。所有图形和规则本地加载，无 CDN 或 API 密钥。 */
'use strict';
const E = window.GameEngine;
const GAMES = {
  cube: ['🧊', '魔方探索', '转动 · 空间'],
  color: ['🎨', '颜色分类', '观察 · 颜色'],
  shape: ['🔷', '图形配对', '发现 · 形状'],
  memory: ['🌙', '记忆翻牌', '记忆 · 配对'],
  tidy: ['🧺', '物品归位', '整理 · 生活']
};
const DIFFICULTIES = ['轻松', '进阶', '挑战'];
const DESCRIPTIONS = {
  cube: '试着把魔方的六个面变成各自相同的颜色。每次只转一层，需要时可以看看提示。',
  color: '把颜色卡片放到同色区域。颜色名称也能帮你辨认。',
  shape: '观察图形，找到和它形状相同的目标。',
  memory: '每次翻开两张卡片，找出相同的图案。不一样也没关系，可以慢慢记。',
  tidy: '给物品找到自己的家。可以拖过去，也可以先点物品、再点位置。'
};
let state = null,
  selected = 'cube',
  difficulty = '轻松',
  lastTick = Date.now(),
  message = '',
  hintIds = [],
  axis = 0,
  layer = 1,
  viewX = -24,
  viewY = -32,
  busy = false;
const app = document.getElementById('app');
const esc = s => String(s).replace(/[&<>"']/g, c => ({
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;'
} [c]));
const active = () => state?.current?.status === 'playing';
const now = () => new Date().toISOString();

function host(type, data = {}) {
  window.parent.postMessage({
    isStreamlitMessage: true,
    type,
    ...data
  }, '*');
}

function resize() {
  host('streamlit:setFrameHeight', {
    height: Math.ceil(document.documentElement.getBoundingClientRect().height)
  });
}

function tick() {
  const t = Date.now();
  if (active() && !document.hidden) state.current.active_ms += Math.max(0, t - lastTick);
  lastTick = t;
}

function publish() {
  if (!state) return;
  tick();
  if (state.current) state.current.updated_at = now();
  state.revision = (state.revision || 0) + 1;
  state.selected = selected;
  state.difficulty = difficulty;
  host('streamlit:setComponentValue', {
    value: JSON.parse(JSON.stringify(state)),
    dataType: 'json'
  });
}

function archive() {
  const r = state.current;
  if (r && !state.history.some(x => x.id === r.id) && ['completed', 'exited'].includes(r.status)) {
    state.history.push(JSON.parse(JSON.stringify(r)));
    state.history = state.history.slice(-50);
  }
}

function end(status, reason = '') {
  tick();
  const r = state.current;
  if (!r || !['playing', 'paused'].includes(r.status)) return;
  r.status = status;
  r.exit_reason = reason;
  r.updated_at = now();
  archive();
  hintIds = [];
  publish();
}

function selectGame(id) {
  if (busy) return;
  if (state.current && ['playing', 'paused'].includes(state.current.status)) end('exited', '切换游戏');
  archive();
  state.current = null;
  selected = id;
  hintIds = [];
  message = '';
  publish();
  render();
}

function start() {
  if (busy) return;
  archive();
  const level = DIFFICULTIES.indexOf(difficulty),
    count = [3, 4, 6][level];
  state.current = {
    id: crypto.randomUUID(),
    game: selected,
    difficulty,
    status: 'playing',
    started_at: now(),
    updated_at: now(),
    active_ms: 0,
    moves: 0,
    mistakes: 0,
    hints: 0,
    hint_level: 0,
    assisted_steps: 0,
    progress: 0,
    total: selected === 'cube' ? 1 : count
  };
  const r = state.current;
  r.board = selected === 'cube' ? E.scramble([2, 4, 8][level]) : selected === 'memory' ? E.memory(count) : E.matching(selected, count);
  lastTick = Date.now();
  message = '';
  hintIds = [];
  publish();
  render();
}

function complete() {
  message = '这一局完成啦。你可以休息一下，也可以再探索一次。';
  end('completed');
}

function resetHint() {
  hintIds = [];
  state.current.hint_level = 0;
}

function moveText(m) {
  return `${['左右轴','上下轴','前后轴'][m.axis]} · ${[['左层','中层','右层'],['下层','中层','上层'],['后层','中层','前层']][m.axis][m.layer+1]} · ${m.dir>0?'+90°':'−90°'}`;
}

function nextMove() {
  const h = state.current.board.history;
  return h.length ? E.inverse(h[h.length - 1]) : null;
}
async function turn(move, assisted = false) {
  if (!active() || busy) return;
  busy = true;
  const r = state.current;
  tick();
  const cube = document.querySelector('.cube'),
    group = document.createElement('div');
  group.className = 'turn-layer';
  if (cube) {
    cube.append(group);
    r.board.board.filter(s => s.p[move.axis] === move.layer).forEach(s => {
      const el = document.getElementById(`sticker-${s.id}`);
      if (el) group.append(el);
    });
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      group.style.transition = 'transform 240ms ease';
      group.getBoundingClientRect();
      group.style.transform = `rotate${['X','Y','Z'][move.axis]}(${move.dir*(move.axis===1?90:-90)}deg)`;
      await new Promise(resolve => setTimeout(resolve, 250));
    }
  }
  r.board.board = E.rotate(r.board.board, move);
  r.board.history = E.appendMove(r.board.history, move);
  r.moves++;
  if (assisted) r.assisted_steps++;
  resetHint();
  message = assisted ? '已经演示一步。下一步可以自己试试。' : '已转动一层。';
  if (E.solved(r.board.board)) {
    r.progress = 1;
    complete();
  }
  busy = false;
  publish();
  render();
}

function doMatch(item, target, assisted = false) {
  if (!active() || busy) return;
  const r = state.current,
    result = E.match(r.board, item, target);
  if (result === 'ignored') return;
  r.moves++;
  if (assisted) r.assisted_steps++;
  if (result === 'wrong') {
    r.mistakes++;
    message = '还没有匹配上。看看名称或形状，再试一次。';
  } else {
    resetHint();
    r.progress = r.board.matched.length;
    message = '找到合适的位置了。';
    if (r.progress === r.total) complete();
  }
  publish();
  render();
}

function doFlip(index) {
  if (!active() || busy) return;
  const r = state.current,
    result = E.flip(r.board, index);
  if (result === 'ignored') return;
  r.moves++;
  resetHint();
  if (result === 'wrong') {
    r.mistakes++;
    message = '这两张不一样。记住位置后，点“盖回卡片”。';
  } else if (result === 'correct') {
    r.progress = r.board.matched.length / 2;
    message = '找到一对了。';
    if (r.progress === r.total) complete();
  } else message = '再翻开一张看看。';
  publish();
  render();
}

function hint() {
  if (!active() || busy) return;
  const r = state.current;
  r.hints++;
  r.hint_level = Math.min(3, r.hint_level + 1);
  if (r.game === 'cube') {
    const m = nextMove();
    if (!m) return;
    axis = m.axis;
    layer = m.layer;
    hintIds = r.board.board.filter(s => s.p[m.axis] === m.layer).map(s => s.id);
    message = r.hint_level === 1 ? '金色边框标出了下一步要转的层。' : `下一步：${moveText(m)}。可以按旁边相同方向的按钮。`;
    if (r.hint_level === 3) {
      turn(m, true);
      return;
    }
  } else if (r.game === 'memory') {
    const b = r.board,
      first = b.cards.findIndex((_, i) => !b.matched.includes(i));
    const pair = b.cards.findIndex((v, i) => i !== first && !b.matched.includes(i) && v.pair === b.cards[first].pair);
    hintIds = [first, pair];
    message = r.hint_level === 1 ? '金色边框标出了可以观察的两张卡片。' : '这两张卡片有相同图案。可以自己翻开它们。';
    if (r.hint_level === 3) {
      b.open = [];
      E.flip(b, first);
      E.flip(b, pair);
      r.moves += 2;
      r.assisted_steps++;
      r.progress = b.matched.length / 2;
      resetHint();
      message = '已经演示了一对。';
      if (r.progress === r.total) complete();
    }
  } else {
    const item = r.board.items.find(i => !r.board.matched.includes(i.id));
    hintIds = [item.id];
    message = r.hint_level === 1 ? '金色边框标出了一个物品和它的位置。' : `先选“${item.label}”，再点“${item.target}”。`;
    if (r.hint_level === 3) {
      doMatch(item.id, item.id, true);
      return;
    }
  }
  publish();
  render();
}

function cubeHTML(r) {
  const stickers = r.board.board.map(s => {
    const [x, y, z] = s.p, [nx, ny, nz] = s.n;
    let rot = nx ? `rotateY(${nx*90}deg)` : ny ? `rotateX(${ny*90}deg)` : nz === -1 ? 'rotateY(180deg)' : '';
    return `<div id="sticker-${s.id}" class="sticker ${hintIds.includes(s.id)?'layer-hint':''}" style="background:${E.COLORS[s.face]};transform:translate3d(${x*62+nx*31}px,${-y*62-ny*31}px,${z*62+nz*31}px) ${rot}">${({R:'红',L:'橙',U:'白',D:'黄',F:'绿',B:'蓝'})[s.face]}</div>`;
  }).join('');
  return `<p class="instruction">转动魔方，让每个面都变成同一种颜色。</p><div class="cube-layout"><div class="cube-stage" aria-label="三维魔方，可拖动空白处查看其他面"><div class="cube" style="transform:rotateX(${viewX}deg) rotateY(${viewY}deg)">${stickers}</div></div><div class="cube-tools"><label>1. 选择方向<select id="axis">${['左右轴','上下轴','前后轴'].map((s,i)=>`<option value="${i}" ${axis===i?'selected':''}>${s}</option>`).join('')}</select></label><label>2. 选择一层<select id="layer">${[['左层','中层','右层'],['下层','中层','上层'],['后层','中层','前层']][axis].map((s,i)=>`<option value="${i-1}" ${layer===i-1?'selected':''}>${s}</option>`).join('')}</select></label><div class="actions"><button data-turn="1">+90° ↻</button><button data-turn="-1">−90° ↺</button></div><button id="view-reset" class="quiet">恢复观察角度</button><div class="cube-note">拖动空白处：改变观察角度。<br>在色块上向右／左滑：将选中层转 +90°／−90°。<br>方向符号以轴为准，换视角后仍保持一致。</div></div></div>`;
}

function matchingHTML(r) {
  const b = r.board;
  return `<p class="instruction">${r.game==='tidy'?'把物品拖到它的位置；也可以先点击物品，再点击位置。':'先点击左边的卡片，再点击右边对应的区域。也可以直接拖放。'}</p><div class="matching-grid"><div><p class="column-title">01 &nbsp; 选择一个${r.game==='tidy'?'物品':'卡片'}</p><div class="items">${b.items.map(i=>`<button class="item ${b.matched.includes(i.id)?'matched':''} ${b.selected===i.id?'selected':''} ${hintIds.includes(i.id)?'hinted':''}" data-item="${i.id}" draggable="${!b.matched.includes(i.id)}" ${b.matched.includes(i.id)?'disabled':''} aria-pressed="${b.selected===i.id}"><span class="symbol" style="color:${i.color}">${i.icon}</span><span>${i.label}</span>${b.matched.includes(i.id)?'<span>✓</span>':''}</button>`).join('')}</div></div><div><p class="column-title">02 &nbsp; 找到它的位置</p><div class="targets">${b.targets.map(i=>`<button class="target ${b.matched.includes(i.id)?'matched':''} ${hintIds.includes(i.id)?'hinted':''}" data-target="${i.id}" ${b.matched.includes(i.id)?'disabled':''}>${r.game==='shape'?`<span class="symbol">${i.icon}</span>`:r.game==='color'?`<span style="color:${i.color}">●</span>`:'⌂'} ${i.target} ${b.matched.includes(i.id)?'✓':''}</button>`).join('')}</div></div></div>`;
}

function memoryHTML(r) {
  const b = r.board;
  return `<p class="instruction">翻开两张卡片，找到相同的图案。</p><div class="memory-grid">${b.cards.map((c,i)=>{const open=b.open.includes(i)||b.matched.includes(i)||(r.hint_level===2&&hintIds.includes(i));return `<button class="memory-card ${open?'open':''} ${b.matched.includes(i)?'matched':''} ${hintIds.includes(i)?'hinted':''}" data-card="${i}" aria-label="第${i+1}张卡片${open?'，'+c.icon:'，未翻开'}" ${b.matched.includes(i)||b.open.includes(i)?'disabled':''}>${open?c.icon:'✦'}</button>`;}).join('')}</div>${b.open.length===2?'<div style="text-align:center;margin-top:16px"><button id="cover">盖回卡片，继续寻找</button></div>':''}`;
}

function render() {
  if (!state) return;
  const r = state.current,
    isRunning = r && ['playing', 'paused'].includes(r.status),
    finished = r && ['completed', 'exited'].includes(r.status);
  let content = '';
  if (!r) {
    content = `<div class="intro"><div class="big">${GAMES[selected][0]}</div><h2>${GAMES[selected][1]}</h2><p>${DESCRIPTIONS[selected]}</p><span class="pill">${difficulty} · ${selected==='cube'?[2,4,8][DIFFICULTIES.indexOf(difficulty)]+' 步打乱':[3,4,6][DIFFICULTIES.indexOf(difficulty)]+(selected==='memory'?' 对卡片':' 个目标')}</span><br><button class="primary" id="start">开始探索 →</button></div>`;
  } else if (finished) {
    content = `<div class="result"><div style="font-size:40px">${r.status==='completed'?'🌿':'☁️'}</div><h2>${r.status==='completed'?'完成这一站啦':'这一局已经结束'}</h2><p>${r.status==='completed'?'谢谢你的耐心探索。':'休息也是探索的一部分，想玩的时候再来。'}<br>有效时间 ${Math.floor(r.active_ms/1000)} 秒 · 操作 ${r.moves} 次 · 提示 ${r.hints} 次 · 演示 ${r.assisted_steps} 步</p><button id="start" class="primary">再玩一次</button></div>`;
  } else if (r.status === 'paused') {
    content = '<div class="paused"><span style="font-size:42px">☁️</span><h2>休息一下，没关系</h2><p class="small">计时已暂停。准备好后再继续。</p><button class="primary" id="resume">继续探索</button></div>';
  } else {
    content = `<div class="statusbar"><span><strong id="timer">${Math.floor(r.active_ms/1000)}</strong> 秒</span><span><strong>${r.moves}</strong> 次操作</span><span><strong>${r.hints}</strong> 次提示</span><span class="pill">${r.game==='cube'?'目标：六面同色':r.progress+' / '+r.total+' 已完成'}</span></div><div class="progress"><span style="width:${r.progress/r.total*100}%"></span></div>${r.game==='cube'?cubeHTML(r):r.game==='memory'?memoryHTML(r):matchingHTML(r)}<div class="feedback" role="status" aria-live="polite">${esc(message)}</div><div class="support"><button id="hint">${['💡 看看提示','💡 告诉我怎么做','💡 演示一步','💡 看看提示'][r.hint_level]}</button><span class="small">${r.game==='cube'?'提示按本局操作逆序还原，不保证最少步数。':'可以慢慢来，没有倒计时。'}</span></div>`;
  }
  app.innerHTML = `<div class="shell"><div class="hero"><div><div class="eyebrow">STARTRACK · EXPLORE AT YOUR PACE</div><h1>每一次尝试，都是新发现</h1><p>选一颗喜欢的星球，从一个小小的挑战开始。</p></div><div class="orbit" aria-hidden="true">🪐</div></div><nav class="game-tabs" aria-label="选择游戏">${Object.entries(GAMES).map(([id,g])=>`<button class="game-tab ${selected===id?'active':''}" data-game="${id}" aria-pressed="${selected===id}"><span class="icon">${g[0]}</span><span class="name">${g[1]}</span><span class="tag">${g[2]}</span></button>`).join('')}</nav><div class="toolbar"><label>探索难度 <select id="difficulty" ${isRunning?'disabled':''}>${DIFFICULTIES.map(d=>`<option ${d===difficulty?'selected':''}>${d}</option>`).join('')}</select></label><div class="actions">${isRunning?`<button id="pause">${r.status==='paused'?'继续':'暂停一下'}</button><button id="exit" class="quiet danger">结束这一局</button>`:'<span class="small">不赶时间，也不需要比较</span>'}</div></div><section class="play-area" aria-label="游戏区域">${content}</section><p class="footer">课堂演示作品 · 游戏记录用于回顾操作过程，不用于诊断或评价儿童能力。</p></div>`;
  bind();
  requestAnimationFrame(resize);
}

function bind() {
  const on = (id, fn) => {
    const el = document.getElementById(id);
    if (el) el.onclick = fn;
  };
  document.querySelectorAll('[data-game]').forEach(b => b.onclick = () => selectGame(b.dataset.game));
  document.getElementById('difficulty').onchange = e => {
    difficulty = e.target.value;
    publish();
    render();
  };
  on('start', start);
  on('hint', hint);
  on('exit', () => {
    if (busy) return;
    end('exited', '主动结束');
    render();
  });
  const pause = () => {
    if (busy) return;
    tick();
    state.current.status = active() ? 'paused' : 'playing';
    lastTick = Date.now();
    publish();
    render();
  };
  on('pause', pause);
  on('resume', pause);
  document.querySelectorAll('[data-item]').forEach(b => {
    b.onclick = () => {
      if (!active()) return;
      state.current.board.selected = Number(b.dataset.item);
      message = '已选中卡片，再点右边的位置。';
      publish();
      render();
    };
    b.ondragstart = e => {
      e.dataTransfer.setData('text/plain', b.dataset.item);
      e.dataTransfer.effectAllowed = 'move';
    };
  });
  document.querySelectorAll('[data-target]').forEach(b => {
    b.onclick = () => {
      const item = state.current.board.selected;
      if (item === null) {
        message = '先选左边的一个卡片吧。';
        render();
        return;
      }
      doMatch(item, Number(b.dataset.target));
    };
    b.ondragover = e => {
      if (!b.disabled) {
        e.preventDefault();
        b.classList.add('drag-over');
      }
    };
    b.ondragleave = () => b.classList.remove('drag-over');
    b.ondrop = e => {
      e.preventDefault();
      const v = e.dataTransfer.getData('text/plain');
      if (/^\d+$/.test(v)) doMatch(Number(v), Number(b.dataset.target));
    };
  });
  document.querySelectorAll('[data-card]').forEach(b => b.onclick = () => doFlip(Number(b.dataset.card)));
  on('cover', () => {
    state.current.board.open = [];
    message = '继续寻找下一对吧。';
    publish();
    render();
  });
  document.querySelectorAll('[data-turn]').forEach(b => b.onclick = () => turn({
    axis,
    layer,
    dir: Number(b.dataset.turn)
  }));
  const ax = document.getElementById('axis'),
    ly = document.getElementById('layer');
  if (ax) ax.onchange = e => {
    if (busy) return;
    axis = Number(e.target.value);
    render();
  };
  if (ly) ly.onchange = e => {
    layer = Number(e.target.value);
  };
  on('view-reset', () => {
    if (busy) return;
    viewX = -24;
    viewY = -32;
    render();
  });
  const stage = document.querySelector('.cube-stage');
  if (stage) {
    let drag = null;
    stage.onpointerdown = e => {
      if (busy || e.button !== 0) return;
      drag = {
        x: e.clientX,
        y: e.clientY,
        viewX,
        viewY,
        sticker: !!e.target.closest('.sticker')
      };
      stage.setPointerCapture(e.pointerId);
    };
    stage.onpointermove = e => {
      if (!drag || drag.sticker) return;
      viewX = Math.max(-85, Math.min(85, drag.viewX - (e.clientY - drag.y) * .5));
      viewY = drag.viewY + (e.clientX - drag.x) * .5;
      document.querySelector('.cube').style.transform = `rotateX(${viewX}deg) rotateY(${viewY}deg)`;
    };
    stage.onpointerup = e => {
      if (drag?.sticker && Math.abs(e.clientX - drag.x) > 30) turn({
        axis,
        layer,
        dir: e.clientX > drag.x ? 1 : -1
      });
      drag = null;
    };
    stage.onpointercancel = () => {
      drag = null;
    };
  }
}
window.addEventListener('message', event => {
  if (event.source !== window.parent || event.data?.type !== 'streamlit:render') return;
  if (!state) {
    state = JSON.parse(JSON.stringify(event.data.args.saved_state || {
      version: 1,
      current: null,
      history: []
    }));
    selected = state.current?.game || state.selected || Object.keys(GAMES).find(id => GAMES[id][1] === event.data.args.preferred) || 'cube';
    difficulty = state.current?.difficulty || state.difficulty || '轻松';
    if (state.current?.status === 'playing') {
      state.current.status = 'paused';
      message = '已暂停，准备好后继续。';
    }
    lastTick = Date.now();
    render();
  } else resize();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden && active()) {
    tick();
    state.current.status = 'paused';
    publish();
    if (!busy) render();
  }
});
setInterval(() => {
  tick();
  const timer = document.getElementById('timer');
  if (timer && state?.current) timer.textContent = Math.floor(state.current.active_ms / 1000);
}, 1000);
setInterval(() => {
  if (active() && !busy) publish();
}, 10000);
new ResizeObserver(resize).observe(app);
host('streamlit:componentReady', {
  apiVersion: 1
});
