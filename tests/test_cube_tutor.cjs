const test = require('node:test');
const assert = require('node:assert/strict');
const E = require('../game_frontend/engine.js');
const T = require('../game_frontend/cube_tutor.js');
let seed = 639;
const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

test('100 个任意打乱（含中层转动），不提供历史，层先法按顺序全部复原', () => {
  let longest = 0;
  for (let k = 0; k < 100; k++) {
    let b = E.cube();
    for (let n = 0; n < 30; n++) b = E.rotate(b, {
      axis: Math.floor(random() * 3),
      layer: Math.floor(random() * 3) - 1,
      dir: random() < .5 ? -1 : 1
    });
    const started = performance.now(),
      plan = T.plan(b);
    longest = Math.max(longest, performance.now() - started);
    let previous = -1;
    for (let i = 0; i < plan.length; i++) {
      const op = plan[i];
      assert(op.stage >= previous);
      previous = op.stage;
      // 图解所用拿法、字母公式与实际执行的世界坐标必须一致。
      const physical = T.parse(op.formula).map(m => T.physical(m, T.holdingBasis(op)));
      assert(same(physical, op.moves));
      b = T.apply(b, op.moves);
      if (!plan[i + 1] || plan[i + 1].stage > op.stage) assert(T.stage(b) > op.stage);
    }
    assert(E.solved(b));
    assert.equal(T.stage(b), 7);
  }
  console.log('100 局最慢规划耗时（ms）:', Math.round(longest));
});

test('每个完整公式保持此前完成的层，换角和换棱不翻坏黄面', () => {
  const h = T.home;
  for (let stage = 1; stage < 7; stage++)
    for (const op of T.actions(stage)) {
      const b = T.apply(h, op.moves),
        byId = new Map(b.map(s => [s.id, s]));
      const fixed = h.filter(s => stage === 1 ? s.face === 'U' && s.p.filter(Boolean).length === 2 : stage === 2 ? s.p[1] === -1 : s.p[1] < 1);
      for (const s of fixed) assert(same(byId.get(s.id), s));
      if (stage >= 4)
        for (const s of h.filter(s => s.face === 'D' && s.p.filter(Boolean).length === 2)) assert.equal(byId.get(s.id).n[1], 1);
      if (stage >= 5)
        for (const s of h.filter(s => s.face === 'D')) assert.equal(byId.get(s.id).n[1], 1);
      if (stage === 6)
        for (const s of h.filter(s => s.p.filter(Boolean).length === 3)) assert(same(byId.get(s.id), s));
    }
});

test('屏幕接触点反投影，任意顶面与教学拿法下可往返', () => {
  for (const view of [
      [-24, -32],
      [156, -32],
      [205, 148],
      [88, 42],
      [-105, 267]
    ])
    for (const basis of [null, T.frame(E.cube())]) {
      for (const s of E.cube()) {
        const p = s.p.map((v, i) => v * 62 + s.n[i] * 31),
          screen = E.projectPoint(p, ...view, basis);
        const actual = E.contactPoint(s, ...screen, ...view, basis);
        assert(actual.every((v, i) => Math.abs(v - p[i]) < 1e-6));
      }
    }
});
