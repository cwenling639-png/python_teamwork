const assert = require('node:assert/strict');
const test = require('node:test');
const E = require('../game_frontend/engine.js');

test('全部九层：四次转动及逆操作都还原，54 个色块不丢失', () => {
  for (let axis = 0; axis < 3; axis++)
    for (let layer = -1; layer <= 1; layer++)
      for (const dir of [-1, 1]) {
        const start = E.cube(),
          move = {
            axis,
            layer,
            dir
          };
        let board = start;
        for (let i = 0; i < 4; i++) board = E.rotate(board, move);
        // -0 和 0 在几何上相同，序列化归一化后比较。
        assert.equal(JSON.stringify(board), JSON.stringify(start));
        board = E.rotate(E.rotate(start, move), E.inverse(move));
        assert.equal(JSON.stringify(board), JSON.stringify(start));
        assert.equal(new Set(board.map(s => s.p.join(',') + '/' + s.n.join(','))).size, 54);
      }
});
test('100 局随机打乱加自由操作，都可用历史逆序恢复', () => {
  for (let k = 0; k < 100; k++) {
    let {
      board,
      history
    } = E.scramble(8);
    assert(!E.solved(board));
    for (let n = 0; n < 15; n++) {
      const move = {
        axis: n % 3,
        layer: n % 3 - 1,
        dir: n % 2 ? 1 : -1
      };
      board = E.rotate(board, move);
      history = E.appendMove(history, move);
    }
    for (const move of [...history].reverse()) board = E.rotate(board, E.inverse(move));
    assert(E.solved(board));
    assert.equal(JSON.stringify(board), JSON.stringify(E.cube()));
  }
});
test('消去紧邻的逆操作，保持操作历史简洁', () => {
  const m = {
    axis: 0,
    layer: 1,
    dir: 1
  };
  assert.deepEqual(E.appendMove([m], E.inverse(m)), []);
});
test('三种分类游戏都能完成，错误和重复点击不增加进度', () => {
  for (const game of ['color', 'shape', 'tidy'])
    for (const count of [3, 4, 6]) {
      const b = E.matching(game, count);
      assert.equal(E.match(b, 0, 1), 'wrong');
      assert.equal(b.matched.length, 0);
      assert.equal(E.match(b, 99, 99), 'ignored');
      for (const i of b.items) {
        assert.equal(E.match(b, i.id, i.id), 'correct');
        assert.equal(E.match(b, i.id, i.id), 'ignored');
      }
      assert.equal(b.matched.length, count);
    }
});
test('翻牌限制两张，错配不会完成；每一对都能找到', () => {
  const b = E.memory(6);
  const first = 0,
    other = b.cards.findIndex(c => c.pair !== b.cards[0].pair);
  assert.equal(E.flip(b, first), 'first');
  assert.equal(E.flip(b, first), 'ignored');
  assert.equal(E.flip(b, other), 'wrong');
  assert.equal(E.flip(b, 2), 'ignored');
  assert.equal(b.matched.length, 0);
  b.open = [];
  for (let pair = 0; pair < 6; pair++) {
    const indices = b.cards.map((c, i) => c.pair === pair ? i : -1).filter(i => i >= 0);
    assert.equal(E.flip(b, indices[0]), 'first');
    assert.equal(E.flip(b, indices[1]), 'correct');
  }
  assert.equal(b.matched.length, 12);
});

test('正面横滑选中所在行，竖滑选中所在列，支持外层和中层', () => {
  for (const sticker of E.cube().filter(s => s.n[2] === 1)) {
    for (const [dx, dy, axis, dir] of [
        [60, 0, 1, 1],
        [-60, 0, 1, -1],
        [0, 60, 0, 1],
        [0, -60, 0, -1]
      ]) {
      const move = E.gestureMove(sticker, dx, dy, 0, 0);
      assert.equal(move.axis, axis);
      assert.equal(move.layer, sticker.p[axis]);
      assert.equal(move.dir, dir);
    }
    assert.equal(E.gestureMove(sticker, 3, -4, 0, 0), null);
  }
});

test('六个面和不同观察角度均按屏幕滑动方向选层，反向滑动得到逆操作', () => {
  const views = {
    R: [-20, -65],
    L: [-20, 65],
    U: [-65, -25],
    D: [65, -25],
    F: [-24, -32],
    B: [-24, 155]
  };
  const layers = new Set();
  for (const sticker of E.cube()) {
    const [vx, vy] = views[sticker.face];
    for (const candidate of E.gestureOptions(sticker, vx, vy)) {
      for (const dir of [-1, 1]) {
        const move = E.gestureMove(sticker, candidate.screen[0] * 70 * dir, candidate.screen[1] * 70 * dir, vx, vy);
        assert.equal(move.axis, candidate.axis);
        assert.equal(move.layer, sticker.p[candidate.axis]);
        assert.equal(move.dir, dir);
        layers.add(move.axis + ':' + move.layer);
      }
    }
  }
  assert.equal(layers.size, 9);
});

test('观察角度跨过正负360度后，投影连续且仍能识别转层', () => {
  for (const point of [
      [62, 93, 0],
      [-93, 62, -62],
      [0, -93, 62]
    ]) {
    const original = E.projectPoint(point, -24, -32);
    for (const [vx, vy] of [
        [336, -32],
        [-384, 328],
        [696, -752]
      ]) {
      const next = E.projectPoint(point, vx, vy);
      assert(Math.abs(next[0] - original[0]) < 1e-9);
      assert(Math.abs(next[1] - original[1]) < 1e-9);
    }
  }
});

test('每层提示选择可见起点，沿提示方向滑动恰好执行建议的那一步', () => {
  for (const [vx, vy] of [
      [-24, -32],
      [156, -32],
      [-204, 148],
      [336, 328]
    ]) {
    for (let axis = 0; axis < 3; axis++)
      for (let layer = -1; layer <= 1; layer++)
        for (const dir of [-1, 1]) {
          const move = {
            axis,
            layer,
            dir
          };
          const guide = E.hintGuide(E.cube(), move, vx, vy);
          assert(guide && guide.facing > 0);
          const sticker = E.cube().find(s => s.id === guide.id);
          const actual = E.gestureMove(sticker, guide.direction[0] * 70, guide.direction[1] * 70, vx, vy);
          assert.equal(actual.axis, axis);
          assert.equal(actual.layer, layer);
          assert.equal(actual.dir, dir);
        }
  }
});
