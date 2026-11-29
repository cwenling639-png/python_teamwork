/* 根据当前 54 个色块规划层先法，不读取操作历史。浏览器/Worker/Node 共用。 */
(function(root) {
  'use strict';
  const E = typeof module !== 'undefined' && module.exports ? require('./engine.js') : root.GameEngine;
  const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const faceMoves = {
    R: [0, 1, -1],
    L: [0, -1, 1],
    U: [1, 1, -1],
    D: [1, -1, 1],
    F: [2, 1, -1],
    B: [2, -1, 1]
  };
  const STAGES = [{
    title: '白色十字',
    goal: '白色在底面，四条侧边与中心同色。',
    formulas: [],
    note: '先找白色棱块，逐个对准侧面中心，再送到底面。这里没有一条通用公式；提示给出当前局面的转法。'
  }, {
    title: '白色角块',
    goal: '完成白色底面和第一层侧面。',
    formulas: ["R U R' U'"],
    note: '右上角公式。先调整顶层，必要时重复；每做完一组，再观察白色角块。'
  }, {
    title: '第二层棱块',
    goal: '把不含黄色的棱块放进第二层。',
    formulas: ["U R U' R' U' F' U F", "U' L' U L U F U' F'"],
    note: '右插 / 左插。错放的棱块需要先取出再插入；提示会给出拿法和准备步。'
  }, {
    title: '黄色十字',
    goal: '只看顶面四条黄色棱块，不急着对齐侧面。',
    formulas: ["F R U R' U' F'"],
    note: '点 → 小拐角 → 横线 → 十字。按提示拿好魔方后，一次完成一组。'
  }, {
    title: '黄色顶面',
    goal: '让四个黄色角块也朝上。',
    formulas: ["R U R' U R U2 R'", "R U2 R' U' R U' R'"],
    note: '小鱼公式及反向公式。按当前角块状态选择一组，可能需要多次。'
  }, {
    title: '顶层角块归位',
    goal: '顶层角块的侧面颜色与中心相符。',
    formulas: ["R U R' U' R' F R2 U' R' U' R U R' F'"],
    note: '换角公式（T 公式）。保持黄色朝上，按提示选择前面；棱块留到最后处理。'
  }, {
    title: '顶层棱块归位',
    goal: '调整最后的棱块，完成六面。',
    formulas: ["R U' R U R U R U' R' U' R2", "R2 U R U R' U' R' U' R' U R'"],
    note: '三棱换位公式及反向公式。角块保持原位，必要时再做一组。'
  }];

  function parse(formula) {
    return formula.trim().split(/\s+/).filter(Boolean).flatMap(token => {
      if (!/^[RLUDFB](2|')?$/.test(token)) throw Error('无效公式：' + token);
      const [axis, layer, dir] = faceMoves[token[0]];
      return Array.from({
        length: token.endsWith('2') ? 2 : 1
      }, () => ({
        axis,
        layer,
        dir: dir * (token.endsWith("'") ? -1 : 1)
      }));
    });
  }
  const apply = (board, moves) => moves.reduce((b, m) => E.rotate(b, m), board);

  function frame(board) {
    const center = face => board.find(s => s.face === face && s.p.filter(v => v !== 0).length === 1).n;
    const up = center('D'),
      front = center('F'),
      right = cross(up, front);
    return [right, up, front];
  }

  function logical(board, basis = frame(board)) {
    return board.map(s => ({
      ...s,
      p: basis.map(v => dot(s.p, v)),
      n: basis.map(v => dot(s.n, v))
    }));
  }

  function physical(move, basis) {
    const axis = basis[move.axis].findIndex(v => v !== 0),
      sign = basis[move.axis][axis];
    return {
      axis,
      layer: move.layer * sign,
      dir: move.dir * sign
    };
  }

  function holdingBasis(op) {
    return [0, 1, 2].map(axis => {
      const mapped = yawMove({
        axis,
        layer: 1,
        dir: 1
      }, op.yaw);
      return op.basis[mapped.axis].map(v => v * mapped.layer);
    });
  }
  const home = logical(E.cube());
  const count = s => s.p.filter(v => v !== 0).length;
  const ids = (color, type) => home.filter(s => s.face === color && count(s) === type).map(s => s.id);
  const whiteEdges = ids('U', 2),
    whiteCorners = ids('U', 3),
    yellowEdges = ids('D', 2),
    yellowCorners = ids('D', 3);
  const middleEdges = home.filter(s => count(s) === 2 && s.p[1] === 0 && s.n[2] !== 0).map(s => s.id);
  const coordKey = s => s.p.join(',') + '/' + s.n.join(',');
  const equal = (a, b) => coordKey(a) === coordKey(b);

  function stage(board) {
    const b = logical(board),
      byId = new Map(b.map(s => [s.id, s]));
    const exact = list => list.every(id => equal(byId.get(id), home.find(s => s.id === id)));
    if (!exact(whiteEdges)) return 0;
    if (!exact(whiteCorners)) return 1;
    if (!exact(middleEdges)) return 2;
    if (!yellowEdges.every(id => byId.get(id).n[1] === 1)) return 3;
    if (!yellowCorners.every(id => byId.get(id).n[1] === 1)) return 4;
    if (!exact(yellowCorners)) return 5;
    if (!exact(yellowEdges)) return 6;
    return 7;
  }

  function yawMove(m, k) {
    let axis = [0, 0, 0];
    axis[m.axis] = 1;
    for (let i = 0; i < k; i++) axis = E.rotate([{
      p: axis,
      n: axis
    }], {
      axis: 1,
      layer: axis[1],
      dir: 1
    })[0].p;
    const a = axis.findIndex(v => v !== 0),
      sign = axis[a];
    return {
      axis: a,
      layer: m.layer * sign,
      dir: m.dir * sign
    };
  }

  function actions(s) {
    const out = [];
    if (s === 0) {
      for (const f of Object.keys(faceMoves))
        for (const suffix of ['', "'", '2']) out.push({
          formula: f + suffix,
          moves: parse(f + suffix),
          yaw: 0,
          kind: 'cross'
        });
      return out;
    }
    if (s < 6)
      for (const formula of ['U', "U'", 'U2']) out.push({
        formula,
        moves: parse(formula),
        yaw: 0,
        kind: 'setup'
      });
    for (const formula of STAGES[s].formulas)
      for (let yaw = 0; yaw < 4; yaw++) out.push({
        formula,
        yaw,
        kind: 'formula',
        moves: parse(formula).map(m => yawMove(m, yaw))
      });
    return out;
  }
  const domains = {};

  function domain(type) {
    if (domains[type]) return domains[type];
    const coords = home.filter(s => count(s) === type),
      index = new Map(coords.map((s, i) => [coordKey(s), i]));
    return domains[type] = {
      coords,
      index
    };
  }
  const tables = {};

  function table(s) {
    if (tables[s]) return tables[s];
    const pieceIds = [whiteEdges, whiteCorners, middleEdges, yellowEdges, yellowCorners, yellowCorners, yellowEdges][s];
    const {
      coords,
      index
    } = domain([2, 3, 2, 2, 3, 3, 2][s]);
    const ops = actions(s),
      trans = ops.map(op => Uint8Array.from(coords.map(c => index.get(coordKey(apply([c], op.moves)[0])))));
    const goal = pieceIds.map(id => index.get(coordKey(home.find(s => s.id === id))));
    return tables[s] = {
      pieceIds,
      coords,
      index,
      ops,
      trans,
      goal
    };
  }
  const pack = a => ((a[0] * 24 + a[1]) * 24 + a[2]) * 24 + a[3];

  function unpack(n) {
    const d = n % 24;
    n = (n - d) / 24;
    const c = n % 24;
    n = (n - c) / 24;
    return [Math.floor(n / 24), n % 24, c, d];
  }

  function search(board, s) {
    const t = table(s),
      byId = new Map(board.map(st => [st.id, st]));
    const initial = pack(t.pieceIds.map(id => t.index.get(coordKey(byId.get(id))))),
      target = pack(t.goal);
    const goal = s === 3 || s === 4 ? n => unpack(n).every(i => t.coords[i].n[1] === 1) : n => n === target;
    const parents = new Int32Array(24 ** 4).fill(-1),
      used = new Int16Array(24 ** 4),
      queue = new Int32Array(24 ** 4);
    parents[initial] = initial;
    queue[0] = initial;
    let head = 0,
      tail = 1,
      found = -1;
    while (head < tail) {
      const n = queue[head++];
      if (goal(n)) {
        found = n;
        break;
      }
      const [a, b, c, d] = unpack(n);
      for (let j = 0; j < t.trans.length; j++) {
        const tr = t.trans[j],
          next = ((tr[a] * 24 + tr[b]) * 24 + tr[c]) * 24 + tr[d];
        if (parents[next] !== -1) continue;
        parents[next] = n;
        used[next] = j;
        queue[tail++] = next;
      }
    }
    if (found === -1) throw Error('当前状态无法生成层先法提示，请重新开始这一局。');
    const path = [];
    for (let n = found; n !== initial; n = parents[n]) path.push(t.ops[used[n]]);
    return path.reverse();
  }

  function plan(board) {
    const basis = frame(board);
    let b = logical(board, basis);
    const initial = stage(board),
      result = [];
    for (let s = initial; s < 7; s++) {
      const path = search(b, s);
      // 十字准备步与连续顶层准备步合成一组，公式本身保持完整。
      for (const op of path) {
        b = apply(b, op.moves);
        const last = result[result.length - 1];
        if (last && last.stage === s && last.kind === op.kind && op.kind !== 'formula') {
          last.formula += ' ' + op.formula;
          last.moves.push(...op.moves.map(m => physical(m, basis)));
        } else result.push({
          stage: s,
          kind: op.kind,
          yaw: op.yaw,
          formula: op.formula,
          moves: op.moves.map(m => physical(m, basis)),
          basis
        });
      }
    }
    if (!E.solved(b)) throw Error('层先法规划未能完成复原。');
    return result;
  }
  const api = {
    STAGES,
    parse,
    apply,
    frame,
    logical,
    physical,
    stage,
    plan,
    actions,
    home,
    yawMove,
    holdingBasis
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.CubeTutor = api;
})(typeof window !== 'undefined' ? window : globalThis);
