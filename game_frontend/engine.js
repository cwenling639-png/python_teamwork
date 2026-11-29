/* 纯游戏规则：浏览器和 Node 测试共用，不依赖界面或网络。 */
(function(root) {
  'use strict';
  const COLORS = {
    R: '#de5b64',
    L: '#f5a34a',
    U: '#f8f7ed',
    D: '#f4d45f',
    F: '#68b991',
    B: '#6e9bd8'
  };

  function cube() {
    const out = [];
    for (const [face, axis, sign] of [
        ['R', 0, 1],
        ['L', 0, -1],
        ['U', 1, 1],
        ['D', 1, -1],
        ['F', 2, 1],
        ['B', 2, -1]
      ]) {
      for (let a = -1; a <= 1; a++)
        for (let b = -1; b <= 1; b++) {
          const p = [0, 0, 0],
            n = [0, 0, 0],
            other = [0, 1, 2].filter(i => i !== axis);
          p[axis] = sign;
          p[other[0]] = a;
          p[other[1]] = b;
          n[axis] = sign;
          out.push({
            id: out.length,
            p,
            n,
            face
          });
        }
    }
    return out;
  }

  function vector(v, axis, dir) {
    const [x, y, z] = v;
    if (axis === 0) return [x, -dir * z, dir * y];
    if (axis === 1) return [dir * z, y, -dir * x];
    return [-dir * y, dir * x, z];
  }

  function rotate(stickers, move) {
    if (![0, 1, 2].includes(move.axis) || ![-1, 0, 1].includes(move.layer) || ![-1, 1].includes(move.dir)) throw Error('无效转动');
    return stickers.map(s => s.p[move.axis] === move.layer ? {
      ...s,
      p: vector(s.p, move.axis, move.dir),
      n: vector(s.n, move.axis, move.dir)
    } : {
      ...s,
      p: [...s.p],
      n: [...s.n]
    });
  }
  const inverse = m => ({
    ...m,
    dir: -m.dir
  });

  function solved(stickers) {
    const faces = new Map();
    for (const s of stickers) {
      const k = s.n.join(',');
      if (faces.has(k) && faces.get(k) !== s.face) return false;
      faces.set(k, s.face);
    }
    return stickers.length === 54 && faces.size === 6;
  }

  function shuffle(list, random = Math.random) {
    const out = [...list];
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }

  function scramble(count, random = Math.random) {
    const history = [];
    let board = cube(),
      last = -1;
    for (let i = 0; i < count; i++) {
      let axis = Math.floor(random() * 3);
      if (axis === last) axis = (axis + 1) % 3;
      const move = {
        axis,
        layer: random() < .5 ? -1 : 1,
        dir: random() < .5 ? -1 : 1
      };
      board = rotate(board, move);
      history.push(move);
      last = axis;
    }
    return {
      board,
      history
    };
  }

  function appendMove(history, move) {
    const out = [...history],
      last = out[out.length - 1];
    if (last && last.axis === move.axis && last.layer === move.layer && last.dir === -move.dir) out.pop();
    else out.push(move);
    return out;
  }

  // 和页面 CSS 的 rotateX(...) rotateY(...) 使用同一投影顺序。
  // 模型 y 向上，屏幕 y 向下；先转观察角，再做透视投影。
  function cameraPoint(point, viewX, viewY, basis = null) {
    if (basis) point = basis.map(v => v.reduce((sum, x, i) => sum + x * point[i], 0));
    const rx = viewX * Math.PI / 180,
      ry = viewY * Math.PI / 180;
    const [x, up, z] = point, y = -up;
    const vx = Math.cos(ry) * x + Math.sin(ry) * z;
    const vz = -Math.sin(ry) * x + Math.cos(ry) * z;
    const vy = Math.cos(rx) * y - Math.sin(rx) * vz;
    const depth = Math.sin(rx) * y + Math.cos(rx) * vz;
    return [vx, vy, depth];
  }

  function projectPoint(point, viewX, viewY, basis = null) {
    const [x, y, z] = cameraPoint(point, viewX, viewY, basis);
    const scale = 850 / (850 - z);
    return [x * scale, y * scale];
  }

  // 在屏幕坐标中旋转观察方向，避免翻到黄面后水平拖动被倒置的世界轴反转。
  function orbitBasis(viewX, viewY, basis, dx, dy) {
    const ax = -dy * .5 * Math.PI / 180,
      ay = dx * .5 * Math.PI / 180;
    const columns = [0, 1, 2].map(i => {
      const unit = [0, 0, 0];
      unit[i] = 1;
      const [x, y, z] = cameraPoint(unit, viewX, viewY, basis);
      const nx = Math.cos(ay) * x + Math.sin(ay) * z,
        nz = -Math.sin(ay) * x + Math.cos(ay) * z;
      return [nx, -(Math.cos(ax) * y - Math.sin(ax) * nz), Math.sin(ax) * y + Math.cos(ax) * nz];
    });
    return [0, 1, 2].map(row => columns.map(c => c[row]));
  }

  // 每个面有两种滑动方向。转轴与面法线垂直，层号取按下色块的位置。
  // 返回正向转动在当前屏幕上的单位方向，用于锁定一层并跟随拖动。
  function gestureOptions(sticker, viewX, viewY, contact = null, basis = null) {
    const origin = contact || sticker.p.map((v, i) => v * 62 + sticker.n[i] * 31);
    const from = projectPoint(origin, viewX, viewY, basis);
    return [0, 1, 2].filter(axis => sticker.n[axis] === 0).map(axis => {
      const a = [0, 0, 0];
      a[axis] = 1;
      // 速度为转轴 × 接触点（不能用面法线替代半径）。翻面后仍按屏幕运动选方向。
      const tangent = [a[1] * origin[2] - a[2] * origin[1], a[2] * origin[0] - a[0] * origin[2], a[0] * origin[1] - a[1] * origin[0]];
      const to = projectPoint(origin.map((v, i) => v + tangent[i] * .001), viewX, viewY, basis);
      const dx = to[0] - from[0],
        dy = to[1] - from[1];
      const length = Math.hypot(dx, dy);
      return {
        axis,
        layer: sticker.p[axis],
        screen: [dx / length, dy / length],
        length
      };
    }).filter(option => option.length > 0.0001);
  }

  // 屏幕射线与被按下的色块平面相交，得到真正的接触点。
  function contactPoint(sticker, sx, sy, viewX, viewY, basis = null) {
    const rx = viewX * Math.PI / 180,
      ry = viewY * Math.PI / 180;
    const undo = ([x, y, z]) => {
      const cy = Math.cos(rx) * y + Math.sin(rx) * z;
      const cz = -Math.sin(rx) * y + Math.cos(rx) * z;
      const p = [Math.cos(ry) * x - Math.sin(ry) * cz, -cy, Math.sin(ry) * x + Math.cos(ry) * cz];
      return basis ? [0, 1, 2].map(i => basis.reduce((sum, v, j) => sum + v[i] * p[j], 0)) : p;
    };
    const camera = undo([0, 0, 850]),
      ray = undo([sx, sy, -850]);
    const dot = (a, b) => a.reduce((sum, v, i) => sum + v * b[i], 0);
    const t = (93 - dot(camera, sticker.n)) / dot(ray, sticker.n);
    return camera.map((v, i) => v + t * ray[i]);
  }

  function gestureMove(sticker, dx, dy, viewX, viewY, threshold = 12, contact = null, basis = null) {
    if (Math.hypot(dx, dy) < threshold) return null;
    const options = gestureOptions(sticker, viewX, viewY, contact, basis).map(option => ({
      ...option,
      distance: dx * option.screen[0] + dy * option.screen[1]
    })).sort((a, b) => Math.abs(b.distance) - Math.abs(a.distance));
    const best = options[0];
    if (!best || Math.abs(best.distance) < threshold) return null;
    return {
      ...best,
      dir: best.distance > 0 ? 1 : -1
    };
  }

  // 选一个朝向观察者的侧面色块作为滑动起点，避免箭头落在背面或被遮挡。
  function hintGuide(stickers, move, viewX, viewY, basis = null) {
    if (!move) return null;
    const candidates = stickers.filter(s => s.p[move.axis] === move.layer && s.n[move.axis] === 0)
      .map(s => {
        const facing = cameraPoint(s.n, viewX, viewY, basis)[2];
        const origin = s.p.map((v, i) => v * 62 + s.n[i] * 31);
        const option = gestureOptions(s, viewX, viewY, null, basis).find(o => o.axis === move.axis);
        return {
          id: s.id,
          point: projectPoint(origin, viewX, viewY, basis),
          direction: option?.screen.map(v => v * move.dir),
          facing,
          score: facing - Math.hypot(...s.p) * 0.08
        };
      }).filter(c => c.facing * 850 > 100 && c.direction).sort((a, b) => b.score - a.score);
    return candidates[0] || null;
  }
  const ITEMS = {
    color: [
      ['红色', '●', '#de5b64'],
      ['黄色', '●', '#e4bc31'],
      ['蓝色', '●', '#5790cf'],
      ['绿色', '●', '#499d79'],
      ['紫色', '●', '#9b7dcc'],
      ['橙色', '●', '#e39845']
    ],
    shape: [
      ['圆形', '●'],
      ['正方形', '■'],
      ['三角形', '▲'],
      ['菱形', '◆'],
      ['五角星', '★'],
      ['爱心', '♥']
    ],
    tidy: [
      ['书本', '📚', '书架'],
      ['牙刷', '🪥', '洗漱台'],
      ['衣服', '👕', '衣柜'],
      ['积木', '🧩', '玩具箱'],
      ['苹果', '🍎', '果篮'],
      ['鞋子', '👟', '鞋架']
    ]
  };

  function matching(game, count, random = Math.random) {
    const values = shuffle(ITEMS[game], random).slice(0, count).map((v, i) => ({
      id: i,
      label: v[0],
      icon: v[1],
      target: game === 'tidy' ? v[2] : v[0],
      color: game === 'color' ? v[2] : '#648c9c'
    }));
    return {
      items: shuffle(values, random),
      targets: shuffle(values, random),
      matched: [],
      selected: null
    };
  }

  function memory(pairs, random = Math.random) {
    return {
      cards: shuffle(['🌙', '🍎', '🐳', '🌼', '🚀', '🐻'].slice(0, pairs).flatMap((icon, pair) => [{
        icon,
        pair
      }, {
        icon,
        pair
      }]), random),
      matched: [],
      open: []
    };
  }

  function match(board, itemId, targetId) {
    if (board.matched.includes(itemId)) return 'ignored';
    if (!board.items.some(x => x.id === itemId) || !board.targets.some(x => x.id === targetId)) return 'ignored';
    if (itemId !== targetId) return 'wrong';
    board.matched.push(itemId);
    board.selected = null;
    return 'correct';
  }

  function flip(board, index) {
    if (!Number.isInteger(index) || index < 0 || index >= board.cards.length || board.open.length === 2 || board.open.includes(index) || board.matched.includes(index)) return 'ignored';
    board.open.push(index);
    if (board.open.length < 2) return 'first';
    const [a, b] = board.open;
    if (board.cards[a].pair === board.cards[b].pair) {
      board.matched.push(a, b);
      board.open = [];
      return 'correct';
    }
    return 'wrong';
  }
  const api = {
    COLORS,
    cube,
    rotate,
    inverse,
    solved,
    shuffle,
    scramble,
    appendMove,
    projectPoint,
    orbitBasis,
    contactPoint,
    gestureOptions,
    gestureMove,
    hintGuide,
    matching,
    memory,
    match,
    flip
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GameEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
