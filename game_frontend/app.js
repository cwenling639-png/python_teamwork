/* 沈研：Streamlit 自定义组件。所有图形和规则本地加载，无 CDN 或 API 密钥。 */
'use strict';
const E = window.GameEngine;
const A = window.GameActivities;
const T = window.CubeTutor;
const GAMES = {
  cube: ['🧊', '魔方探索', '转动 · 空间'],
  color: ['🎨', '颜色分类', '观察 · 颜色'],
  shape: ['🔷', '图形配对', '找规律 · 认轮廓'],
  memory: ['🌙', '记忆翻牌', '记忆 · 配对'],
  tidy: ['🧺', '物品归位', '按用途 · 分一分']
};
const DIFFICULTIES = ['轻松', '进阶', '挑战'];
const DESCRIPTIONS = {
  cube: '试着把魔方的六个面变成各自相同的颜色。每次只转一层，需要时可以看看提示。',
  color: '把颜色卡片放到同色区域。颜色名称也能帮你辨认。',
  shape: '看看图片按什么顺序重复，选出接下来的图案。也可以切换到熟悉的形状找家。',
  memory: '每次翻开两张卡片，找出相同的图案。不一样也没关系，可以慢慢记。',
  tidy: '把用途相近的物品放到同一个家。一个位置可以放好几件物品。'
};
let state = null,
  selected = 'cube',
  difficulty = '轻松',
  playMode = 'pattern',
  lastTick = Date.now(),
  message = '',
  hintIds = [],
  viewX = -24,
  viewY = -32,
  busy = false;
let viewBasis = null,
  formulaPlaying = false,
  stopFormula = false,
  planning = false;
let acknowledgedRevision = 0;
let cancelCubeGesture = () => {};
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
  state.playMode = playMode;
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
  stopFormula = true;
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
    mode: selected === 'shape' ? playMode : selected === 'tidy' ? 'sorting' : 'classic',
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
  stopFormula = true;
  viewBasis = null;
  r.board = selected === 'cube' ? E.scramble([2, 4, 8][level]) : selected === 'memory' ? E.memory(count) : E.matching(selected, count);
  if (selected === 'shape' && playMode === 'pattern') {
    r.board = A.patterns(level);
    r.total = r.board.rounds.length;
  }
  if (selected === 'tidy') {
    r.board = A.sorting(level);
    r.total = r.board.items.length;
  }
  if (selected === 'memory' && level === 0) r.board.preview = true;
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

function nextMove() {
  const t = state.current?.tutor;
  return t?.plan[t.index]?.moves[t.step] || null;
}

function showCubeHint() {
  const r = state.current,
    move = nextMove();
  if (!move) {
    hintIds = [];
    return;
  }
  hintIds = r.board.board.filter(s => s.p[move.axis] === move.layer).map(s => s.id);
}

function viewTransform() {
  const signs = [1, -1, 1];
  const matrix = viewBasis ? ` matrix3d(${[0,1,2,3].flatMap(col=>[0,1,2,3].map(row=>row===3||col===3?(row===col?1:0):viewBasis[row][col]*signs[row]*signs[col])).join(',')})` : '';
  return `rotateX(${viewX}deg) rotateY(${viewY}deg)${matrix}`;
}

function teachingView() {
  const t = state.current?.tutor,
    op = t?.plan[t.index];
  viewBasis = op ? T.holdingBasis(op) : T.frame(state.current.board.board);
  viewX = -24;
  viewY = -32;
}

async function formulaHint() {
  if (!active() || busy || planning || formulaPlaying) return;
  const r = state.current;
  r.hints++;
  planning = true;
  message = '正在观察当前色块，准备这一组层先法提示…';
  render();
  await new Promise(resolve => setTimeout(resolve, 30));
  try {
    if (!active() || state.current !== r) return;
    let t = r.tutor;
    if (!t) t = r.tutor = {
      plan: T.plan(r.board.board),
      index: 0,
      step: 0,
      before: r.board.board
    };
    else if (t.step === t.plan[t.index]?.moves.length) {
      t.index++;
      t.step = 0;
      t.before = r.board.board;
    }
    if (!t.plan[t.index]) {
      delete r.tutor;
      message = '当前魔方已复原。';
      return;
    }
    r.hint_level = 1;
    showCubeHint();
    message = '这一组的拿法和图解已经准备好。可以自己转，也可以演示整个公式。';
  } catch (error) {
    delete r.tutor;
    message = error.message;
  } finally {
    planning = false;
    publish();
    render();
  }
}

async function demoFormula() {
  if (!active() || busy || planning || formulaPlaying || !nextMove()) return;
  const r = state.current,
    t = r.tutor;
  r.hints++;
  formulaPlaying = true;
  stopFormula = false;
  teachingView();
  render();
  document.querySelector('.cube-stage')?.scrollIntoView({
    block: 'center'
  });
  try {
    while (!stopFormula && state.current === r && active() && r.tutor === t && nextMove()) {
      await turn(nextMove(), true);
      if (!nextMove()) break;
      await new Promise(resolve => setTimeout(resolve, 650));
    }
  } finally {
    formulaPlaying = false;
    if (state.current === r && active()) {
      message = nextMove() ? '演示已停下，可以继续这组公式或自己转。' : '这组完成了。观察一下魔方，再点“提示一个公式”。';
      publish();
      render();
    }
  }
}

function hintOverlay(r) {
  if (r.hint_level < 1) return '';
  const guide = E.hintGuide(r.board.board, nextMove(), viewX, viewY, viewBasis);
  if (!guide) return '';
  const [x, y] = guide.point, [dx, dy] = guide.direction;
  const angle = Math.atan2(dy, dx) * 180 / Math.PI;
  return `<div class="hint-swipe" data-guide-sticker="${guide.id}" style="left:calc(50% + ${x}px);top:calc(50% + ${y}px);transform:translate(-20px,-20px) rotate(${angle}deg)"><svg viewBox="0 0 100 40" aria-hidden="true"><path d="M20 20 H83 M68 7 L83 20 L68 33" fill="none" stroke="white" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 20 H83 M68 7 L83 20 L68 33" fill="none" stroke="#183e47" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="20" cy="20" r="10" fill="#fff2a7" stroke="#183e47" stroke-width="4"/></svg></div>`;
}

function sliceGroup(move) {
  const cube = document.querySelector('.cube');
  const group = document.createElement('div');
  group.className = 'turn-layer';
  cube.append(group);
  state.current.board.board.filter(s => s.p[move.axis] === move.layer).forEach(s => {
    const el = document.getElementById(`sticker-${s.id}`);
    if (el) group.append(el);
  });
  return group;
}

function sliceTransform(axis, degrees) {
  return `rotate${['X','Y','Z'][axis]}(${degrees * (axis === 1 ? 1 : -1)}deg)`;
}

async function turn(move, assisted = false, preview = null) {
  if (!active() || busy || !move) return;
  busy = true;
  const r = state.current;
  const expected = nextMove(),
    t = r.tutor;
  const follows = expected && ['axis', 'layer', 'dir'].every(k => expected[k] === move[k]);
  const overlay = document.querySelector('.cube-hint-overlay');
  if (overlay) overlay.hidden = true;
  tick();
  const group = preview || sliceGroup(move);
  if (group) {
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      group.style.transition = 'transform 240ms ease';
      group.getBoundingClientRect();
      group.style.transform = sliceTransform(move.axis, move.dir * 90);
      await new Promise(resolve => setTimeout(resolve, 250));
    }
  }
  r.board.board = E.rotate(r.board.board, move);
  r.board.history = E.appendMove(r.board.history, move);
  r.moves++;
  if (assisted) r.assisted_steps++;
  resetHint();
  if (t && follows) t.step++;
  else if (t) {
    delete r.tutor;
    stopFormula = true;
  }
  message = t && !follows ? '已按你的方向转动。你换了一种转法，下次提示会从当前状态重新安排。' : '已转动一层。';
  if (E.solved(r.board.board)) {
    r.progress = 1;
    complete();
  } else if (follows) {
    r.hint_level = 1;
    showCubeHint();
    message = nextMove() ? '这一步完成了，图解已标出下一步。' : '这组公式完成了。先观察一下，再点“提示一个公式”。';
  }
  busy = false;
  publish();
  render();
}

function doMatch(item, target, assisted = false) {
  if (!active() || busy) return;
  const r = state.current,
    result = r.board.kind === 'sorting' ? A.sort(r.board, item, target) : E.match(r.board, item, target);
  if (result === 'ignored') return;
  r.moves++;
  if (assisted) r.assisted_steps++;
  if (result === 'wrong') {
    r.mistakes++;
    message = '没关系，换一个位置试试。';
  } else {
    resetHint();
    r.progress = r.board.matched.length;
    message = r.game === 'tidy' ? `已经给${r.progress}件物品找到家了。可以接着选下一件。` : `找到合适的位置了，已完成${r.progress}个。`;
    if (r.progress === r.total) complete();
  }
  publish();
  render();
}

function doFlip(index) {
  if (!active() || busy) return;
  const r = state.current,
    result = r.board.preview ? 'ignored' : E.flip(r.board, index);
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
  if (r.board.preview || r.board.answered) return;
  if (r.game === 'cube') {
    formulaHint();
    return;
  }
  r.hints++;
  r.hint_level = Math.min(3, r.hint_level + 1);
  if (r.board.kind === 'pattern') {
    const q = r.board.rounds[r.board.index];
    if (r.board.answered) return;
    hintIds = [q.answer];
    message = r.hint_level === 1 ? '看金色边框的图案，再看看前面的顺序。' : `这一组“${q.rule.join('、')}”重复出现。下一张是${q.answer}。`;
    if (r.hint_level === 3) { doPattern(q.answer, true); return; }
    publish(); render(); return;
  }
  if (r.game === 'memory') {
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
    r.board.selected = item.id;
    hintIds = [item.id];
    message = r.hint_level === 1 ? '金色边框标出了一个物品和它的位置。' : `先选“${item.label}”，再点“${item.target}”。`;
    if (r.hint_level === 3) {
      doMatch(item.id, A.targetId(item), true);
      return;
    }
  }
  publish();
  render();
}

function doPattern(name, assisted = false) {
  if (!active() || busy) return;
  const r = state.current, result = A.answerPattern(r.board, name);
  if (result === 'ignored') return;
  r.moves++;
  if (result === 'wrong') {
    r.mistakes++;
    message = '没关系，看看哪一组图案重复出现，再试一次。';
  } else {
    if (assisted) r.assisted_steps++;
    resetHint();
    r.progress = r.board.matched.length;
    message = '你接上了这一组规律。准备好后再看下一题。';
    if (r.progress === r.total) complete();
  }
  publish(); render();
}

function patternHTML(r) {
  const b = r.board, q = b.rounds[b.index];
  const groups = [q.sequence.slice(0,q.rule.length), q.sequence.slice(q.rule.length)];
  return `<div class="pattern-board"><p class="instruction">第 ${b.index + 1} / ${r.total} 题 · 接下来是哪张图？</p><p class="small">每行从左往右看，两组图案按同样的顺序出现。</p><div class="pattern-sequence">${groups.map((group,g)=>`<div class="pattern-run" style="--rule-size:${group.length}"><span class="run-label">第${g+1}组 →</span>${group.map((name,i)=>`<div class="sequence-tile"><span class="step-number">${g*q.rule.length+i+1}</span>${GameArt.render('shape',{label:name})}<span>${esc(name)}</span></div>`).join('')}</div>`).join('')}</div><p class="pattern-question">${b.answered?'✓ 接上啦：'+esc(q.answer):'下一张：？从下面选一个'}</p><div class="pattern-options">${q.options.map(name=>`<button data-pattern="${name}" class="pattern-option ${hintIds.includes(name)?'hinted':''}" ${b.answered?'disabled':''}>${GameArt.render('shape',{label:name})}<span>${esc(name)}</span></button>`).join('')}</div>${b.answered?'<button id="next-pattern" class="primary">准备好了，下一题 →</button>':''}</div>`;
}

function cubeHTML(r) {
  const tutor = r.tutor,
    op = tutor?.plan[tutor.index];
  const controls = `<div class="cube-controls"><p>${op?`<strong>${T.STAGES[op.stage].title}</strong> · 已转 ${tutor.step} / ${op.moves.length} 步<br><code>${esc(op.formula)}</code>`:'想学下一步时，点下面的提示。'}</p><div class="actions"><button id="hint" ${planning||formulaPlaying?'disabled':''}>${planning?'正在准备…':'💡 提示一个公式'}</button>${op?`<button id="demo-formula" class="primary" ${formulaPlaying||!nextMove()?'disabled':''}>${tutor.step?'继续演示这组':'演示整个公式'}</button><button id="demo-step" ${formulaPlaying||!nextMove()?'disabled':''}>只演示下一步</button><button id="stop-demo" ${formulaPlaying?'':'hidden'}>停止演示</button>`:''}</div></div>`;
  const suggested = r.hint_level >= 1 ? nextMove() : null;
  const stickers = r.board.board.map(s => {
    const [x, y, z] = s.p, [nx, ny, nz] = s.n;
    let rot = nx ? `rotateY(${nx*90}deg)` : ny ? `rotateX(${ny*90}deg)` : nz === -1 ? 'rotateY(180deg)' : '';
    const color = ({
      R: '红',
      L: '橙',
      U: '白',
      D: '黄',
      F: '绿',
      B: '蓝'
    })[s.face];
    let arrow = '';
    if (suggested && s.p[suggested.axis] === suggested.layer && s.n[suggested.axis] === 0) {
      // 将转动方向变换到色块自身的二维坐标，让箭头随视角自然变化。
      const a = [0, 0, 0];
      a[suggested.axis] = suggested.dir;
      const t = [a[1] * nz - a[2] * ny, a[2] * nx - a[0] * nz, a[0] * ny - a[1] * nx];
      const localX = nx ? -nx * t[2] : nz === -1 ? -t[0] : t[0];
      const localY = ny ? ny * t[2] : -t[1];
      arrow = `<span class="sticker-arrow" style="transform:rotate(${Math.atan2(localY, localX)*180/Math.PI}deg)" aria-hidden="true">➜</span>`;
    }
    return `<div id="sticker-${s.id}" data-sticker="${s.id}" class="sticker ${hintIds.includes(s.id)?'layer-hint':''}" role="button" tabindex="0" aria-label="${color}色色块，拖动或按方向键转动所在行列" style="background:${E.COLORS[s.face]};transform:translate3d(${x*62+nx*31}px,${-y*62-ny*31}px,${z*62+nz*31}px) ${rot}">${arrow}</div>`;
  }).join('');
  return `<p class="instruction">按住一个色块，沿着它所在的一行或一列滑动。</p><div class="cube-layout"><div class="cube-workspace"><div class="cube-stage" aria-label="三维魔方，拖动色块转动一层，拖动空白处可连续翻转360度"><div class="cube" style="transform:${viewTransform()}">${stickers}</div><div class="cube-hint-overlay">${hintOverlay(r)}</div></div><div class="cube-gesture-help"><span>👆 拖色块转一层 · 拖空白看六面</span><button id="view-reset" class="quiet">恢复观察角度</button></div><p class="cube-note">鼠标按住拖动，或用手指滑动；松手后转动一格。轻点不会转动，拖回原处可以取消。</p>${controls}</div>${CubeLesson.sidebar(r.tutor?.plan[r.tutor.index]?.stage ?? T.stage(r.board.board))}</div>${CubeLesson.current(r)}`;
}

function matchingHTML(r) {
  const b = r.board;
  // 单张待配图片与全部目标放在一起；点目标即可完成，不依赖跨屏拖动。
  const current = b.items.find(i => i.id === b.selected && !b.matched.includes(i.id)) || b.items.find(i => !b.matched.includes(i.id));
  if (current) b.selected = current.id;
  const card = (item, target) => {
    const grouped = b.kind === 'sorting';
    const members = target && grouped ? b.items.filter(i => A.targetId(i) === item.id) : [];
    const matched = target && grouped ? members.every(i => b.matched.includes(i.id)) : b.matched.includes(item.id),
      selected = !target && b.selected === item.id;
    const label = grouped && target ? `${item.label} · ${item.target}` : GameArt.label(r.game, item, target);
    const hinted = target && grouped ? b.items.some(i => hintIds.includes(i.id) && A.targetId(i) === item.id) : hintIds.includes(item.id);
    const count = target && grouped ? `${members.filter(i => b.matched.includes(i.id)).length}/${members.length} 件已放好` : '';
    return `<button class="${target?'target':'item'} ${matched?'matched':''} ${selected?'selected':''} ${hinted?'hinted':''}" data-${target?'target':'item'}="${item.id}" ${target?'':`draggable="${!matched}" aria-pressed="${selected}"`} ${matched?'disabled':''} aria-label="${label}${matched?'，已完成':''}">${GameArt.render(r.game,item,target)}<span class="card-label">${label}</span><span class="card-state">${count || (matched?'✓ 已放好':selected?'已选中':'')}</span></button>`;
  };
  return `<div class="compact-matching"><p class="instruction matching-instruction">当前图片已选中，点一下它要去的位置就好。</p><div class="item-picker" aria-label="切换待配图片">${b.items.map((i,n)=>`<button data-choose-item="${i.id}" aria-pressed="${b.selected===i.id}" ${b.matched.includes(i.id)?'disabled':''}>${b.matched.includes(i.id)?'✓':n+1} ${esc(GameArt.label(r.game,i))}</button>`).join('')}</div><div class="matching-workbench"><div class="current-item"><p class="column-title">这张图片要去哪里？</p>${current?card(current,false):''}<span class="small">也可以拖动图片 →</span></div><div class="nearby-targets"><p class="column-title">点一个位置，放好后自动换下一张</p><div class="targets">${b.targets.map(i=>card(i,true)).join('')}</div></div></div></div>`;
}

function memoryHTML(r) {
  const b = r.board;
  const names = ['苹果', '皮球', '书本', '鞋子', '积木', '牙刷'];
  return `<p class="instruction">${b.preview?'先看看图片的位置。记好了再开始，不赶时间。':'翻开两张卡片，找到相同的图案。'}</p>${b.preview?'<button id="memory-ready" class="primary">记好了，开始翻牌</button>':''}<div class="memory-grid">${b.cards.map((c,i)=>{const open=b.preview||b.open.includes(i)||b.matched.includes(i)||(r.hint_level===2&&hintIds.includes(i));const name=names[c.pair];return `<button class="memory-card ${open?'open':''} ${b.matched.includes(i)?'matched':''} ${hintIds.includes(i)?'hinted':''}" data-card="${i}" aria-label="第${i+1}张卡片${open?'，'+name:'，未翻开'}" ${b.preview||b.matched.includes(i)||b.open.includes(i)?'disabled':''}>${open?GameArt.render('tidy',{label:name})+'<span>'+name+'</span>':'<span class="card-back">✦</span><span class="small">'+(i+1)+'</span>'}</button>`;}).join('')}</div>${b.open.length===2?'<div style="text-align:center;margin-top:16px"><button id="cover">盖回卡片，继续寻找</button></div>':''}`;
}

function resultHTML(r) {
  const done = r.status === 'completed';
  const praise = {cube:'你让六个面重新变成同色，完成了一次空间探索。',color:'你给不同颜色找到了合适的位置。',shape:r.mode === 'pattern'?'你发现了图片重复的规律。':'你辨认出了不同形状的轮廓。',memory:'你记住了图片的位置，找到了全部伙伴。',tidy:'你按用途整理好了物品，每件东西都有自己的家。'};
  return `<div class="result"><div class="result-badge" aria-hidden="true">${done?'🌿':'☁️'}</div><span class="eyebrow">${esc(GAMES[r.game][1])} · ${esc(r.difficulty)}</span><h2>${done?'完成这一站啦':'这一局已经结束'}</h2><p>${done?praise[r.game]:'休息也是探索的一部分，想玩的时候再来。'}</p>${done?`<p class="completion-note">${r.assisted_steps?'这次和演示一起完成了。下次也可以按自己的节奏尝试。':r.mistakes?'你愿意再试一次，并找到了方法。':r.hints?'你借助提示找到了方法。需要帮助也没关系。':'谢谢你的耐心探索。'}</p>`:''}<div class="result-actions"><button id="start" class="primary">再玩一次</button>${done&&DIFFICULTIES.indexOf(r.difficulty)<2?'<button id="next-level">试试下一难度</button>':''}<button id="another-game">换个游戏</button><button id="rest-game" class="quiet">先休息一下</button></div><details class="run-details"><summary>查看本局记录</summary><p>有效时间 ${Math.floor(r.active_ms/1000)} 秒 · 操作 ${r.moves} 次 · 提示 ${r.hints} 次 · 演示 ${r.assisted_steps} 步</p></details></div>`;
}

function render() {
  if (!state) return;
  cancelCubeGesture();
  const r = state.current,
    isRunning = r && ['playing', 'paused'].includes(r.status),
    finished = r && ['completed', 'exited'].includes(r.status);
  let content = '';
  if (!r) {
    content = `<div class="intro"><div class="big">${GAMES[selected][0]}</div><h2>${GAMES[selected][1]}</h2><p>${selected==='shape'&&playMode==='classic'?'观察生活中的图形，把图片放到相同形状的底板上。':DESCRIPTIONS[selected]}</p><span class="pill">${difficulty} · ${A.description(selected,DIFFICULTIES.indexOf(difficulty),playMode)}</span><br><button class="primary" id="start">开始探索 →</button></div>`;
  } else if (finished) {
    content = resultHTML(r);
  } else if (r.status === 'paused') {
    content = '<div class="paused"><span style="font-size:42px">☁️</span><h2>休息一下，没关系</h2><p class="small">计时已暂停。准备好后再继续。</p><button class="primary" id="resume">继续探索</button></div>';
  } else {
    content = `<div class="statusbar"><span><strong id="timer">${Math.floor(r.active_ms/1000)}</strong> 秒</span><span><strong>${r.moves}</strong> 次操作</span><span><strong>${r.hints}</strong> 次提示</span><span class="pill">${r.game==='cube'?'目标：六面同色':r.progress+' / '+r.total+' 已完成'}</span></div><div class="progress"><span style="width:${r.progress/r.total*100}%"></span></div>${r.game==='cube'?cubeHTML(r):r.game==='memory'?memoryHTML(r):r.board.kind==='pattern'?patternHTML(r):matchingHTML(r)}<div class="feedback" role="status" aria-live="polite">${esc(message)}</div><div class="support"><div class="actions"><button id="${r.game==='cube'?'unused-cube-hint':'hint'}" ${r.game==='cube'?'hidden':''} ${r.board.preview||r.board.answered?'disabled':''}>${r.game==='cube'?(planning?'正在准备…':'💡 提示一个公式'):['💡 看看提示','💡 告诉我怎么做','💡 演示一步','💡 看看提示'][r.hint_level]}</button></div><span class="small">${r.game==='cube'?'一次学一组公式，随时可以停下来。':'可以慢慢来，没有倒计时。'}</span></div>`;
  }
  app.innerHTML = `<div class="shell"><div class="hero"><div><div class="eyebrow">STARTRACK · EXPLORE AT YOUR PACE</div><h1>每一次尝试，都是新发现</h1><p>选一颗喜欢的星球，从一个小小的挑战开始。</p></div><div class="orbit" aria-hidden="true">🪐</div></div><nav class="game-tabs" aria-label="选择游戏">${Object.entries(GAMES).map(([id,g])=>`<button class="game-tab ${selected===id?'active':''}" data-game="${id}" aria-pressed="${selected===id}"><span class="icon">${g[0]}</span><span class="name">${g[1]}</span><span class="tag">${g[2]}</span></button>`).join('')}</nav><div class="toolbar"><label>探索难度 <select id="difficulty" ${isRunning?'disabled':''}>${DIFFICULTIES.map(d=>`<option ${d===difficulty?'selected':''}>${d}</option>`).join('')}</select></label>${selected==='shape'?`<label>探索玩法 <select id="play-mode" ${isRunning?'disabled':''}><option value="pattern" ${playMode==='pattern'?'selected':''}>图形规律</option><option value="classic" ${playMode==='classic'?'selected':''}>形状找家</option></select></label>`:''}<div class="actions">${isRunning?`<button id="pause">${r.status==='paused'?'继续':'暂停一下'}</button><button id="exit" class="quiet danger">结束这一局</button>`:'<span class="small">不赶时间，也不需要比较</span>'}</div></div><p class="level-guide">${A.description(selected,DIFFICULTIES.indexOf(difficulty),playMode)} · 难度可以自己选</p><section class="play-area" aria-label="游戏区域">${content}</section><p class="footer">课堂演示作品 · 游戏记录用于回顾操作过程，不用于诊断或评价儿童能力。</p></div>`;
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
  const modeSelect = document.getElementById('play-mode');
  if (modeSelect) modeSelect.onchange = e => {
    playMode = e.target.value; publish(); render();
  };
  on('next-level', () => {
    difficulty = DIFFICULTIES[Math.min(2, DIFFICULTIES.indexOf(state.current.difficulty) + 1)];
    selectGame(selected);
  });
  on('another-game', () => {
    const ids = Object.keys(GAMES);
    selectGame(ids[(ids.indexOf(selected) + 1) % ids.length]);
  });
  on('rest-game', () => {
    selectGame(selected);
    const intro = document.querySelector('.intro');
    if (intro) intro.insertAdjacentHTML('afterbegin', '<p role="status" class="rest-note">可以休息了。想继续的时候，再点开始。</p>');
    resize();
  });
  on('next-pattern', () => {
    if (!active() || !A.nextPattern(state.current.board)) return;
    resetHint(); message = ''; publish(); render();
  });
  document.querySelectorAll('[data-pattern]').forEach(b => b.onclick = () => doPattern(b.dataset.pattern));
  on('memory-ready', () => {
    if (!active()) return;
    state.current.board.preview = false;
    message = '先翻开一张，再找它的伙伴。'; publish(); render();
  });
  on('hint', hint);
  on('demo-step', () => {
    if (!active() || busy || formulaPlaying) return;
    state.current.hints++;
    turn(nextMove(), true);
  });
  on('demo-formula', demoFormula);
  on('stop-demo', () => {
    stopFormula = true;
  });
  on('teaching-view', () => {
    if (!busy) {
      teachingView();
      render();
    }
  });
  on('exit', () => {
    if (busy) return;
    stopFormula = true;
    end('exited', '主动结束');
    render();
  });
  const pause = () => {
    if (busy) return;
    stopFormula = true;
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
      message = '已选中图片，点一下目标位置就好。';
      publish();
      render();
    };
    b.ondragstart = e => {
      e.dataTransfer.setData('text/plain', b.dataset.item);
      e.dataTransfer.effectAllowed = 'move';
    };
  });
  document.querySelectorAll('[data-choose-item]').forEach(b => b.onclick = () => {
    if (!active()) return;
    state.current.board.selected = Number(b.dataset.chooseItem);
    resetHint(); message = '已换好图片，选一个位置吧。'; publish(); render();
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
  on('view-reset', () => {
    if (busy) return;
    viewX = -24;
    viewY = -32;
    viewBasis = null;
    render();
  });
  const stage = document.querySelector('.cube-stage');
  if (stage) {
    let drag = null;
    cancelCubeGesture = () => {
      if (!drag) return;
      const previous = drag;
      drag = null;
      if (previous.group) {
        const cube = document.querySelector('.cube');
        if (cube)
          while (previous.group.firstChild) cube.append(previous.group.firstChild);
        previous.group.remove();
      }
      stage.classList.remove('dragging');
      const overlay = document.querySelector('.cube-hint-overlay');
      if (overlay) overlay.hidden = false;
      if (stage.hasPointerCapture(previous.pointerId)) stage.releasePointerCapture(previous.pointerId);
    };
    stage.onpointerdown = e => {
      if (busy || formulaPlaying || planning || !active() || !e.isPrimary || e.button !== 0 || drag) return;
      const stickerEl = e.target.closest('[data-sticker]');
      drag = {
        pointerId: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        viewX,
        viewY,
        viewBasis,
        sticker: stickerEl ? state.current.board.board.find(s => s.id === Number(stickerEl.dataset.sticker)) : null,
        move: null,
        group: null,
        distance: 0
      };
      if (drag.sticker) {
        const rect = stage.getBoundingClientRect();
        drag.contact = E.contactPoint(drag.sticker, e.clientX - rect.x - rect.width / 2, e.clientY - rect.y - rect.height / 2, viewX, viewY, viewBasis);
      }
      e.preventDefault();
      stage.classList.add('dragging');
      stage.setPointerCapture(e.pointerId);
    };
    const updateDrag = e => {
      if (!drag || e.pointerId !== drag.pointerId) return;
      const dx = e.clientX - drag.x,
        dy = e.clientY - drag.y;
      if (!drag.sticker) {
        viewBasis = E.orbitBasis(drag.viewX, drag.viewY, drag.viewBasis, dx, dy);
        viewX = 0;
        viewY = 0;
        document.querySelector('.cube').style.transform = viewTransform();
        const overlay = document.querySelector('.cube-hint-overlay');
        if (overlay) overlay.innerHTML = hintOverlay(state.current);
        return;
      }
      if (!drag.move) {
        drag.move = E.gestureMove(drag.sticker, dx, dy, drag.viewX, drag.viewY, 12, drag.contact, viewBasis);
        if (!drag.move) return;
        drag.group = sliceGroup(drag.move);
        const overlay = document.querySelector('.cube-hint-overlay');
        if (overlay) overlay.hidden = true;
      }
      drag.distance = dx * drag.move.screen[0] + dy * drag.move.screen[1];
      const degrees = Math.max(-90, Math.min(90, drag.distance * 0.8));
      drag.group.style.transform = sliceTransform(drag.move.axis, degrees);
    };
    stage.onpointermove = updateDrag;
    stage.onpointerup = e => {
      if (!drag || e.pointerId !== drag.pointerId) return;
      updateDrag(e);
      if (!drag.move || Math.abs(drag.distance) < 24) {
        cancelCubeGesture();
        return;
      }
      const {
        move,
        group,
        distance
      } = drag;
      drag = null;
      stage.classList.remove('dragging');
      if (stage.hasPointerCapture(e.pointerId)) stage.releasePointerCapture(e.pointerId);
      turn({
        axis: move.axis,
        layer: move.layer,
        dir: distance > 0 ? 1 : -1
      }, false, group);
    };
    stage.onpointercancel = stage.onlostpointercapture = e => {
      if (drag?.pointerId === e.pointerId) cancelCubeGesture();
    };
    stage.onkeydown = e => {
      if (e.key === 'Escape') {
        cancelCubeGesture();
        return;
      }
      const delta = {
        ArrowLeft: [-50, 0],
        ArrowRight: [50, 0],
        ArrowUp: [0, -50],
        ArrowDown: [0, 50]
      } [e.key];
      const el = e.target.closest('[data-sticker]');
      if (!delta || !el || busy || formulaPlaying || planning || drag) return;
      e.preventDefault();
      const sticker = state.current.board.board.find(s => s.id === Number(el.dataset.sticker));
      const move = E.gestureMove(sticker, ...delta, viewX, viewY, 12, null, viewBasis);
      if (move) turn({
        axis: move.axis,
        layer: move.layer,
        dir: move.dir
      });
    };
  }
}
window.addEventListener('blur', () => cancelCubeGesture());
window.addEventListener('message', event => {
  if (event.source !== window.parent || event.data?.type !== 'streamlit:render') return;

  const args = event.data.args || {};

  acknowledgedRevision = args.saved_state?.revision || 0;

  // 第一次初始化
  if (!state) {
    state = JSON.parse(JSON.stringify(args.saved_state || {
      version: 1,
      current: null,
      history: []
    }));

    const preferred = args.preferred;

    // 推荐模块传来的游戏编号优先
    if (preferred && GAMES[preferred]) {
      selected = preferred;
      state.current = null;
    } else {
      selected = state.current?.game || state.selected || 'cube';
    }

    difficulty = state.current?.difficulty || state.difficulty || '轻松';
    playMode = (state.current?.game === 'shape' ? state.current.mode : null) || state.playMode || 'pattern';
    if (state.current?.status === 'playing') {
      state.current.status = 'paused';
      message = '已暂停，准备好后继续。';
    }

    lastTick = Date.now();
    render();

  } else {
    // 后续收到推荐模块传来的游戏编号
    const preferred = args.preferred;

    if (preferred && GAMES[preferred]) {
      selected = preferred;

      // 只在当前没有正在进行的游戏时切换
      if (!state.current ||
          ['completed', 'exited'].includes(state.current.status)) {
        state.current = null;
        message = '';
        hintIds = [];
        render();
        publish();
        return;
      }
    }

    resize();
  }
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
