/* 原创矢量图解：每个公式有拿法、逐步状态图和正对该面的转向图。 */
(function(root) {
  'use strict';
  const T = root.CubeTutor,
    E = root.GameEngine;
  const names = {
    R: '右',
    L: '左',
    U: '上',
    D: '下',
    F: '前',
    B: '后'
  };
  const colors = {
    R: '红',
    L: '橙',
    U: '白',
    D: '黄',
    F: '绿',
    B: '蓝'
  };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  } [c]));
  const project = ([x, y, z]) => [57 + (x - z) * 14, 47 + (x + z) * 7 - y * 16];

  function cubeDiagram(board, move = null) {
    const polygons = board.filter(s => s.n.some(v => v === 1)).sort((a, b) => (a.p[0] + a.p[2] + a.p[1]) - (b.p[0] + b.p[2] + b.p[1])).map(s => {
      const axis = s.n.findIndex(v => v !== 0),
        axes = [0, 1, 2].filter(i => i !== axis);
      const pts = [
        [-.46, -.46],
        [.46, -.46],
        [.46, .46],
        [-.46, .46]
      ].map(([a, b]) => {
        const p = s.p.map((v, i) => v + s.n[i] * .5);
        p[axes[0]] += a;
        p[axes[1]] += b;
        return project(p).join(',');
      }).join(' ');
      const marked = move && s.p[move.axis] === move.layer;
      return `<polygon points="${pts}" fill="${E.COLORS[s.face]}" stroke="${marked?'#a66b0c':'#354c45'}" stroke-width="${marked?1.7:.65}"/>`;
    }).join('');
    return `<svg class="lesson-cube" viewBox="0 0 114 100" aria-hidden="true">${polygons}</svg>`;
  }

  function faceDiagram(board, token) {
    const move = T.parse(token)[0],
      normal = [0, 0, 0];
    normal[move.axis] = move.layer;
    // 每个面都从外面正视；右/上方向固定，箭头不会随主魔方翻转而倒置。
    const right = move.axis === 0 ? [0, 0, -move.layer] : move.axis === 2 ? [move.layer, 0, 0] : [1, 0, 0];
    const up = move.axis === 1 ? [0, 0, -move.layer] : [0, 1, 0];
    const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
    const tiles = board.filter(s => dot(s.n, normal) === 1).map(s => `<rect x="${25+dot(s.p,right)*12}" y="${25-dot(s.p,up)*12}" width="11" height="11" rx="1" fill="${E.COLORS[s.face]}" stroke="#52645a" stroke-width=".6"/>`).join('');
    const reverse = token.includes("'");
    return `<svg class="lesson-face" viewBox="0 0 62 62" aria-hidden="true">${tiles}<g ${reverse?'transform="translate(62 0) scale(-1 1)"':''}><path d="M10 18 A25 25 0 1 1 9 43" fill="none" stroke="#234a42" stroke-width="2.8"/><path d="M8 51 L9 42 L18 44" fill="none" stroke="#234a42" stroke-width="2.8" stroke-linejoin="round"/></g></svg>`;
  }

  function strip(board, formula, step = -1) {
    let b = board,
      offset = 0;
    return `<div class="formula-strip">${formula.split(/\s+/).map((token,i)=>{
      const moves=T.parse(token), selected=step>=offset && step<offset+moves.length;
      const html=`<figure class="formula-card ${selected?'current':''} ${step>=offset+moves.length?'done':''}" ${selected?'aria-current="step"':''}><figcaption><span>${i+1}</span> <strong>${esc(token)}</strong> · ${names[token[0]]}层</figcaption>${cubeDiagram(b,moves[0])}<div class="face-direction">${faceDiagram(b,token)}<span>正对${names[token[0]]}面<br>${token.endsWith('2')?'转半圈':token.includes("'")?'逆时针 ↺':'顺时针 ↻'}</span></div></figure>`;
      b=T.apply(b,moves);offset+=moves.length;return html;
    }).join('')}</div>`;
  }

  function sidebar(stage) {
    return `<aside class="lesson-sidebar" aria-label="层先法七个阶段"><h3>层先法 · 一层一层来</h3><p class="small">统一拿法：黄上、白下。每组提示会标明前面颜色。</p><ol class="lesson-stages">${T.STAGES.map((s,i)=>`<li class="${i===stage?'active':i<stage?'passed':''}" ${i===stage?'aria-current="step"':''}><details ${i===stage?'open':''}><summary><span>${i<stage?'✓':i+1}</span>${s.title}${i===stage?' · 当前':''}${s.formulas.map(f=>`<code class="stage-formula">${esc(f)}</code>`).join('')}</summary><p>${s.goal}</p><p class="small">${s.note}</p>${s.formulas.map((f,j)=>`<div class="reference-formula"><code>${esc(f)}</code><details><summary>查看${s.formulas.length>1?['第一','第二'][j]+'组':''}公式图解</summary>${strip(T.home,f)}</details></div>`).join('')}</details></li>`).join('')}</ol><details class="notation"><summary>字母和箭头怎么看？</summary><p>R 右、L 左、U 上、D 下、F 前、B 后。每次只转一层。</p><p>不带撇：正对该面看，顺时针 90°；带 ’：逆时针 90°；带 2：半圈（演示分两步）。</p><p>图中金色边线标出转动层，旁边小方格是该面的正视图。下面的大图解对应你当前的魔方；上面手册图以复原状态示意。</p></details></aside>`;
  }

  function current(r) {
    const tutor = r.tutor,
      op = tutor?.plan[tutor.index];
    if (!op) return `<section class="current-formula"><h3>从当前状态开始学</h3><p>点“提示一个公式”，一次只学一组。可以自己照图转，也可以看慢速演示。</p></section>`;
    const basis = T.holdingBasis(op),
      b = T.logical(tutor.before, basis);
    const colorAt = (axis) => colors[b.find(s => s.p.filter(v => v !== 0).length === 1 && s.n[axis] === 1).face];
    const title = op.kind === 'setup' ? '准备：调整顶层' : op.kind === 'cross' ? '白色十字：本次转法' : '本次公式';
    return `<section class="current-formula" aria-label="当前公式图解"><div class="lesson-heading"><div><span class="pill">第 ${op.stage+1} 阶段 · ${T.STAGES[op.stage].title}</span><h3>${title}</h3></div><button id="teaching-view">摆正教学视角</button></div><p class="holding"><strong>拿法：${colorAt(1)}色朝上 · ${colorAt(2)}色朝前 · ${colorAt(0)}色朝右</strong>（整组保持这个拿法）</p><p class="formula-text">${esc(op.formula)}</p><p class="small">已完成 ${tutor.step} / ${op.moves.length} 个 90° 转动。深绿框是下一步；转完这组后再点提示继续。${op.kind==='cross'?'十字阶段按当前局面给出短转法。':''}</p>${strip(b,op.formula,tutor.step)}</section>`;
  }
  root.CubeLesson = {
    sidebar,
    current,
    cubeDiagram
  };
})(window);
