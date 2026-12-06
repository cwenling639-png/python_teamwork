/* 不同玩法的规则和难度说明，界面与测试共用。旧游戏局仍可继续。 */
(function(root) {
  'use strict';
  const E = typeof module !== 'undefined' && module.exports ? require('./engine.js') : root.GameEngine;
  const SHAPES = ['圆形', '正方形', '三角形', '菱形', '五角星', '爱心'];
  const GROUPS = [
    {label: '阅读和学习', home: '书架', objects: ['书本', '铅笔']},
    {label: '洗漱用品', home: '洗漱台', objects: ['牙刷', '毛巾']},
    {label: '穿戴物品', home: '衣柜', objects: ['衣服', '鞋子']},
    {label: '游戏玩具', home: '玩具箱', objects: ['积木', '皮球']}
  ];
  function patterns(level, random = Math.random) {
    const total = [3, 4, 5][level];
    const rules = level === 0 ? [[0, 1]] : level === 1 ? [[0, 0, 1], [0, 1, 1]] : [[0, 1, 2], [0, 1, 2, 1]];
    const rounds = Array.from({length: total}, () => {
      const names = E.shuffle(SHAPES, random);
      const rule = rules[Math.floor(random() * rules.length)].map(i => names[i]);
      const sequence = [...rule, ...rule];
      const answer = rule[0];
      return {sequence, rule, answer,
        options: E.shuffle([answer, ...names.filter(n => n !== answer).slice(0, [1, 2, 3][level])], random)};
    });
    return {kind: 'pattern', rounds, index: 0, answered: false, matched: []};
  }
  function answerPattern(board, name) {
    const round = board.rounds[board.index];
    if (board.answered || !round || !round.options.includes(name)) return 'ignored';
    if (name !== round.answer) return 'wrong';
    board.answered = true;
    board.matched.push(board.index);
    return 'correct';
  }
  function nextPattern(board) {
    if (!board.answered || board.index >= board.rounds.length - 1) return false;
    board.index++; board.answered = false;
    return true;
  }
  function sorting(level, random = Math.random) {
    const groups = E.shuffle(GROUPS, random).slice(0, level + 2);
    const targets = groups.map((g, id) => ({id, label: g.label, target: g.home}));
    const items = groups.flatMap((g, i) => g.objects.map((label, j) => ({id: i * 2 + j, label, target: g.home, targetId: i})));
    return {kind: 'sorting', items: E.shuffle(items, random), targets: E.shuffle(targets, random), matched: [], selected: null};
  }
  function targetId(item) { return item.targetId ?? item.id; }
  function sort(board, itemId, destId) {
    const item = board.items.find(x => x.id === itemId);
    if (!item || board.matched.includes(itemId) || !board.targets.some(t => t.id === destId)) return 'ignored';
    if (targetId(item) !== destId) return 'wrong';
    board.matched.push(itemId); board.selected = null;
    return 'correct';
  }
  function description(game, level, mode) {
    const descriptions = {
      cube: ['2步打乱，认识转层', '4步打乱，练习一组公式', '8步打乱，组合多组公式'],
      color: ['3种颜色，找到同色篮子', '4种颜色，增加辨认选择', '6种颜色，完成更多分类'],
      shape: mode === 'classic' ? ['3个形状，找到轮廓', '4个形状，比较轮廓', '6个形状，仔细辨认'] : ['两种图形交替，2选1，共3题', '重复组合有变化，3选1，共4题', '三种图形组合，4选1，共5题'],
      memory: ['3对图片，先看一看再开始', '4对图片，直接翻牌寻找', '6对图片，记住更多位置'],
      tidy: ['4件物品，分到2个家', '6件物品，分到3个家', '8件物品，分到4个家']
    };
    return descriptions[game][level];
  }
  const api = {patterns, answerPattern, nextPattern, sorting, sort, targetId, description};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GameActivities = api;
})(typeof window !== 'undefined' ? window : globalThis);
