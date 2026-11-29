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
test('消去紧邻的逆操作，保持提示栈正确', () => {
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
