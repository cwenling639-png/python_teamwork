const test = require('node:test');
const assert = require('node:assert/strict');
const A = require('../game_frontend/activities.js');

test('三档图形规律：题数、选项和组合递进；错选与重复点击不增加进度', () => {
  for (let level = 0; level < 3; level++) {
    const board = A.patterns(level);
    assert.equal(board.rounds.length, [3, 4, 5][level]);
    for (const q of board.rounds) {
      assert.equal(q.options.length, level + 2);
      assert.equal(new Set(q.options).size, q.options.length);
      assert.equal(q.sequence.length, q.rule.length * 2);
      assert.equal(q.answer, q.rule[0]);
      assert.equal(A.answerPattern(board, q.options.find(x => x !== q.answer)), 'wrong');
      assert.equal(A.nextPattern(board), false);
      assert.equal(A.answerPattern(board, q.answer), 'correct');
      assert.equal(A.answerPattern(board, q.answer), 'ignored');
      A.nextPattern(board);
    }
    assert.equal(board.matched.length, board.rounds.length);
    assert.equal(A.nextPattern(board), false);
  }
});

test('物品分类允许同一目标接收两件物品，全部档位可完成，错误不吞掉物品', () => {
  for (let level = 0; level < 3; level++) {
    const board = A.sorting(level);
    assert.equal(board.targets.length, level + 2);
    assert.equal(board.items.length, (level + 2) * 2);
    for (const item of board.items) {
      assert.equal(A.sort(board, item.id, board.targets.find(t => t.id !== item.targetId).id), 'wrong');
      assert.equal(A.sort(board, item.id, item.targetId), 'correct');
      assert.equal(A.sort(board, item.id, item.targetId), 'ignored');
    }
    assert.equal(board.matched.length, board.items.length);
    assert.equal(A.sort(board, 999, 0), 'ignored');
  }
});
