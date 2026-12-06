/* 本地矢量图卡：固定轮廓和配色，放大后保持清晰，不依赖系统表情字体。 */
(function(root) {
  const ink = '#38565b';
  const outline = `stroke="${ink}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"`;
  const shadow = '<ellipse cx="100" cy="177" rx="66" ry="10" fill="#dce5da" opacity=".65"/>';
  const SHAPES = {
    '圆形': '<circle cx="100" cy="94" r="60"/>',
    '正方形': '<rect x="43" y="37" width="114" height="114" rx="7"/>',
    '三角形': '<path d="M100 29 L169 153 H31 Z"/>',
    '菱形': '<path d="M100 24 L163 94 L100 164 L37 94 Z"/>',
    '五角星': '<path d="M100 25 L120 69 L169 75 L133 110 L142 161 L100 137 L58 161 L67 110 L31 75 L80 69 Z"/>',
    '爱心': '<path d="M100 157 C75 137 33 109 33 74 C33 31 81 26 100 59 C119 26 167 31 167 74 C167 109 125 137 100 157 Z"/>'
  };
  const SHAPE_LABELS = {
    '圆形': '圆形盘子',
    '正方形': '方形手帕',
    '三角形': '三角三明治',
    '菱形': '菱形风筝',
    '五角星': '星形饼干',
    '爱心': '爱心抱枕'
  };
  const pictures = {
    '铅笔': `<g transform="rotate(30 100 100)" ${outline}><path d="M79 43 H121 V145 H79 Z" fill="#e9be64"/><path d="M79 145 L100 178 L121 145" fill="#edcfaa"/><path d="M94 168 L100 178 L106 168" fill="#394b46"/><rect x="79" y="21" width="42" height="30" rx="7" fill="#dca4ab"/><path d="M91 55 V137 M109 55 V137" stroke="#fff2b8" stroke-width="4"/></g>`,
    '毛巾': `<rect x="32" y="24" width="136" height="151" rx="12" fill="#a5c9d9" ${outline}/><path d="M50 45 V155 M65 45 V155 M135 45 V155 M150 45 V155" stroke="#e6f2f4" stroke-width="7"/><path d="M36 146 H164" stroke="#618da3" stroke-width="5"/><path d="M45 176 V187 M65 176 V187 M85 176 V187 M105 176 V187 M125 176 V187 M145 176 V187" stroke="#618da3" stroke-width="4"/>`,
    '皮球': `<circle cx="100" cy="96" r="72" fill="#e9bf6e" ${outline}/><path d="M100 24 Q65 96 100 168 Q147 96 100 24" fill="#8fb9ca" ${outline}/><path d="M28 96 H172" fill="none" ${outline}/><path d="M57 53 Q44 65 43 80" stroke="white" stroke-width="8" stroke-linecap="round" fill="none"/>`,
    '书本': `<path d="M43 32 H140 Q156 32 156 48 V164 H57 Q43 164 43 150 Z" fill="#77a9d5" ${outline}/><path d="M57 142 H156 V165 H57 Q40 154 57 142" fill="#fff8e6" ${outline}/><path d="M61 35 V139 M62 153 H147" fill="none" stroke="#38678c" stroke-width="4"/><rect x="78" y="57" width="56" height="65" rx="6" fill="#fff7dc"/><path d="M106 68 L112 84 L129 85 L116 96 L120 112 L106 103 L92 112 L96 96 L83 85 L100 84 Z" fill="#e6b94c"/>`,
    '牙刷': `<path d="M91 73 H113 L118 159 Q118 177 102 177 Q86 177 87 159 Z" fill="#6fbcae" ${outline}/><rect x="82" y="27" width="41" height="60" rx="13" fill="#d9eee6" ${outline}/><path d="M91 37 V68 M102 36 V69 M113 37 V68" stroke="#548da1" stroke-width="6" stroke-linecap="round"/><path d="M101 107 V152" stroke="#e8fff7" stroke-width="7" stroke-linecap="round"/>`,
    '衣服': `<path d="M70 39 L42 49 L19 87 L49 105 L61 84 V167 H139 V84 L151 105 L181 87 L158 49 L130 39 Q100 68 70 39 Z" fill="#e4af62" ${outline}/><path d="M78 41 Q100 80 122 41" fill="#fff5d9" ${outline}/><path d="M81 106 H119 M81 124 H119" stroke="#fff0c8" stroke-width="9" stroke-linecap="round"/>`,
    '积木': `<g ${outline}><path d="M35 107 H111 V169 H35 Z" fill="#eaa565"/><path d="M35 107 L56 91 H132 L111 107 Z" fill="#ffd39a"/><path d="M111 107 L132 91 V153 L111 169 Z" fill="#ce884f"/><path d="M91 54 H157 V112 H91 Z" fill="#80aecf"/><path d="M91 54 L112 39 H177 L157 54 Z" fill="#c1ddeb"/><path d="M157 54 L177 39 V97 L157 112 Z" fill="#5c8fae"/><path d="M37 86 L65 37 L94 86 Z" fill="#d78286"/></g>`,
    '苹果': `<path d="M100 61 C78 42 37 58 35 98 C31 140 63 178 84 168 Q100 160 116 168 C137 178 169 140 165 98 C163 58 122 42 100 61 Z" fill="#df6861" ${outline}/><path d="M100 62 Q94 42 106 23" fill="none" stroke="#79543c" stroke-width="8" stroke-linecap="round"/><path d="M107 43 Q122 16 148 29 Q134 54 107 43" fill="#80ad69" ${outline}/><path d="M59 86 Q49 101 55 118" fill="none" stroke="#ffb2a0" stroke-width="10" stroke-linecap="round"/>`,
    '鞋子': `<path d="M33 89 L48 52 Q73 82 94 61 L118 98 Q135 112 166 118 Q183 127 176 153 H24 Q18 125 33 89 Z" fill="#81a9d0" ${outline}/><path d="M24 145 H178 V162 H24 Z" fill="#fff7e6" ${outline}/><path d="M79 80 L105 87 M89 95 L116 102 M104 110 L130 116" stroke="#fff9ee" stroke-width="7" stroke-linecap="round"/><path d="M33 91 Q49 94 52 130 H25" fill="#e9b567" ${outline}/>`,
    '书架': `<rect x="32" y="26" width="136" height="146" rx="7" fill="#e2ba85" ${outline}/><path d="M43 85 H157 M43 146 H157" stroke="#855f43" stroke-width="7"/><path d="M45 171 V180 M155 171 V180" stroke="${ink}" stroke-width="7"/><g ${outline}><rect x="47" y="41" width="22" height="42" rx="2" fill="#81b9ab"/><rect x="74" y="34" width="25" height="49" rx="2" fill="#e5a276"/><rect x="114" y="43" width="22" height="41" rx="2" fill="#89a6ca" transform="rotate(-13 125 64)"/><rect x="51" y="116" width="58" height="27" rx="3" fill="#fff2d0"/></g>`,
    '洗漱台': `<rect x="64" y="19" width="74" height="65" rx="15" fill="#cce4ea" ${outline}/><path d="M78 35 L96 25 M77 50 L113 28" stroke="#f4fcfc" stroke-width="6" stroke-linecap="round"/><path d="M38 125 H162 V174 H38 Z" fill="#91bbae" ${outline}/><path d="M30 102 H170 L157 134 H43 Z" fill="#f9fbef" ${outline}/><ellipse cx="100" cy="109" rx="40" ry="12" fill="#c5dfe1"/><path d="M99 102 V83 Q99 70 113 78 V91" fill="none" ${outline}/><path d="M51 98 V79 M43 94 H62 V111 H43 Z" fill="#eac275" ${outline}/><path d="M100 144 V171" stroke="#527f73" stroke-width="3"/>`,
    '衣柜': `<rect x="35" y="22" width="130" height="152" rx="7" fill="#dfba88" ${outline}/><path d="M100 25 V170" stroke="#9d7850" stroke-width="4"/><path d="M51 172 V181 M149 172 V181" stroke="${ink}" stroke-width="6"/><circle cx="87" cy="105" r="5" fill="${ink}"/><circle cx="113" cy="105" r="5" fill="${ink}"/><path d="M55 49 H145 M100 49 V61 L68 80 H132 L100 61" fill="none" stroke="#805d46" stroke-width="4" stroke-linejoin="round"/>`,
    '玩具箱': `<g ${outline}><circle cx="65" cy="79" r="31" fill="#e4b965"/><rect x="106" y="53" width="48" height="51" rx="5" fill="#86afcd" transform="rotate(12 130 78)"/><path d="M29 94 H171 L160 170 H40 Z" fill="#85b8a5"/><path d="M25 91 H175 V111 H25 Z" fill="#a9d0bc"/></g><path d="M88 137 H112" stroke="#416f60" stroke-width="8" stroke-linecap="round"/><path d="M46 119 V157" stroke="#bfe1c9" stroke-width="7" stroke-linecap="round"/>`,
    '果篮': `<g ${outline}><circle cx="65" cy="88" r="26" fill="#ecb45e"/><circle cx="112" cy="76" r="27" fill="#dda876"/><circle cx="141" cy="101" r="24" fill="#b1c47b"/><path d="M28 104 H172 Q165 168 100 172 Q35 168 28 104 Z" fill="#d7a774"/><path d="M28 104 Q24 36 100 31 Q176 36 172 104" fill="none" stroke-width="8"/></g><path d="M48 124 H153 M59 145 H143 M75 109 L83 164 M125 109 L117 164" stroke="#9e754d" stroke-width="4"/>`,
    '鞋架': `<g ${outline}><path d="M31 52 V175 M169 52 V175" fill="none" stroke-width="9"/><path d="M31 101 H169 M31 163 H169" fill="none" stroke-width="8"/><path d="M48 62 L66 62 L78 80 H104 V96 H46 Z" fill="#d9a077"/><path d="M94 122 L114 122 L127 140 H151 V157 H92 Z" fill="#85b3bf"/></g><path d="M51 88 H100 M98 148 H146" stroke="#fff8e5" stroke-width="5"/>`
  };

  function svg(content) {
    return `<svg class="card-illustration" viewBox="0 0 200 200" aria-hidden="true" focusable="false">${shadow}${content}</svg>`;
  }

  function balloon(color) {
    return `<path d="M100 130 Q83 144 105 155 Q123 165 98 180" fill="none" stroke="#687b75" stroke-width="3"/><ellipse cx="100" cy="76" rx="55" ry="61" fill="${color}" ${outline}/><path d="M94 133 L88 144 H112 L106 133" fill="${color}" ${outline}/><path d="M65 67 Q68 39 86 34" fill="none" stroke="white" stroke-opacity=".75" stroke-width="10" stroke-linecap="round"/>`;
  }

  function basket(color) {
    return `<path d="M46 82 Q46 25 100 25 Q154 25 154 82" fill="none" stroke="${color}" stroke-width="13"/><path d="M29 78 H171 L155 169 H45 Z" fill="${color}" ${outline}/><rect x="25" y="75" width="150" height="19" rx="7" fill="${color}" ${outline}/><path d="M61 106 L67 151 M100 106 V151 M139 106 L133 151" stroke="white" stroke-opacity=".55" stroke-width="9" stroke-linecap="round"/>`;
  }

  function shape(name, target) {
    const form = SHAPES[name];
    if (target) return `<rect x="15" y="13" width="170" height="164" rx="22" fill="#ead4b0" ${outline}/><g fill="#fffaf0" stroke="#947957" stroke-width="5" stroke-dasharray="7 5" stroke-linejoin="round" transform="translate(10 9) scale(.9)">${form}</g>`;
    const fills = {
      '圆形': '#8dbcc9',
      '正方形': '#9bb88b',
      '三角形': '#ebc78e',
      '菱形': '#d79d78',
      '五角星': '#e3bb72',
      '爱心': '#d895a2'
    };
    let detail = '';
    if (name === '圆形') detail = '<circle cx="100" cy="94" r="42" fill="#d8edf0" stroke="#5c8d9a" stroke-width="4"/>';
    if (name === '正方形') detail = '<rect x="55" y="49" width="90" height="90" rx="3" fill="none" stroke="#eef6d9" stroke-width="4" stroke-dasharray="5 5"/>';
    if (name === '三角形') detail = '<path d="M100 54 L149 143 H51 Z" fill="#fff6d4" stroke="#bd955b" stroke-width="3"/><path d="M62 135 H139" stroke="#8caa65" stroke-width="8" stroke-linecap="round"/>';
    if (name === '菱形') detail = '<path d="M100 26 V162 M39 94 H161" stroke="#fff3d8" stroke-width="4"/><path d="M100 165 Q125 180 104 187" fill="none" stroke="#937052" stroke-width="3"/>';
    if (name === '五角星') detail = '<g fill="#9e7049"><circle cx="99" cy="81" r="5"/><circle cx="80" cy="111" r="5"/><circle cx="116" cy="115" r="5"/></g>';
    if (name === '爱心') detail = '<path d="M66 58 Q52 61 51 78" fill="none" stroke="#ffe4e6" stroke-width="7" stroke-linecap="round"/>';
    return `<g fill="${fills[name]}" ${outline}>${form}</g>${detail}`;
  }

  function label(game, item, target = false) {
    if (game === 'color') return item.label + (target ? '收纳篮' : '气球');
    if (game === 'shape') return target ? item.label + '底板' : SHAPE_LABELS[item.label];
    return target ? item.target : item.label;
  }

  function render(game, item, target = false) {
    if (game === 'color') return svg(target ? basket(item.color) : balloon(item.color));
    if (game === 'shape') return svg(shape(item.label, target));
    return svg(pictures[target ? item.target : item.label] || pictures['玩具箱']);
  }
  root.GameArt = {
    render,
    label
  };
})(window);
