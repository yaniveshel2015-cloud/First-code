// "Teen" castaways: the same cast as characters.js drawn with older proportions
// (about 5 heads tall, defined jaw, smaller eyes, no blush) for upper-grade presentations.
const { OL, svgDoc, P, C, E, R, L, G, limb, shade, flame, star4, setMul } = require('./common');
const chars = require('./characters');
const { hair, mouth, BROWS, EXPR, hand, buffHead, buffNeck, hat, fx, VARIANTS } = chars.parts;

const W = 600, H = 900;
const HK = 0.64;                 // head scale (the head is drawn in characters.js coordinates)
const HEAD_AT = [300, 146];      // where the original head centre (300,258) lands
const OUT = 0.88;                // outline weight relative to the chibi set
const HEAD_T = (tilt) => `${tilt ? `rotate(${tilt} 300 230) ` : ''}translate(${HEAD_AT[0]},${HEAD_AT[1]}) scale(${HK}) translate(-300,-258)`;

// muted wardrobe (tribe buffs keep their bright colours)
const LOOK = {
  '01-orange-tom': { top: { type: 'tee', color: '#E9E2D0' }, shorts: '#8E7447' },
  '02-blue-maya': { top: { type: 'tank', color: '#D9695A' }, shorts: '#3D5A80' },
  '03-blue-dan': { top: { type: 'tank', color: '#4F7D4A' }, shorts: '#5E6066' },
  '04-orange-noa': { top: { type: 'tee', color: '#D9A02B' }, shorts: '#56612F' },
  '05-blue-ori': { top: { type: 'tee', color: '#7F8C99', stripe: '#1E88E5' }, shorts: '#2F3E5C', glasses: true },
  '06-orange-shira': { top: { type: 'tank', color: '#7453A8' }, shorts: '#8E7447' },
  '07-orange-moshe': { top: { type: 'tee', color: '#2A8F84' }, shorts: '#54412F' },
  '08-blue-lea': { top: { type: 'tee', color: '#ECE7DC', stripe: '#1E88E5' }, shorts: '#56612F' },
  '09-host': { top: { type: 'shirt', color: '#6C8FAD' }, shorts: '#B5A075', pants: '#B5A075' },
};

// ---------- face (head coordinates) ----------
const EYES = [[258, 268], [342, 268]];
function eyes(kind, lashes) {
  const dot = (rx, ry, dx = 0, dy = 0) => EYES.map(([x, y]) => E(x + dx, y + dy, rx, ry, OL, { stroke: 'none' }) + C(x + dx - 3, y + dy - 4.5, 3.4, '#fff', { stroke: 'none' })).join('');
  let s;
  switch (kind) {
    case 'big': s = EYES.map(([x, y]) => E(x, y, 16, 18, '#fff', { sw: 3.2 }) + C(x, y + 1, 7.5, OL, { stroke: 'none' }) + C(x - 2.5, y - 2, 2.4, '#fff', { stroke: 'none' })).join(''); break;
    case 'closed': s = L('M245,273 Q258,259 271,273', OL, 6) + L('M329,273 Q342,259 355,273', OL, 6); break;
    case 'sly': s = EYES.map(([x, y]) => P(`M${x - 11},${y - 1} A11,11 0 0 0 ${x + 11},${y - 1} Z`, OL, { stroke: 'none' }) + C(x - 3, y + 3, 2.6, '#fff', { stroke: 'none' })).join('')
      + L('M243,266 L273,265', OL, 5) + L('M327,265 L357,266', OL, 5); break;
    case 'up': s = dot(9, 12, 3, -4); break;
    case 'narrow': s = dot(9.5, 9.5, 0, 2); break;
    default: s = dot(9.5, 12.5);
  }
  if (lashes && kind !== 'closed') s += L('M246,262 L236,256', OL, 4) + L('M354,262 L364,256', OL, 4);
  return s;
}
const HEAD_D = 'M180,258 A120,114 0 0 1 420,258 C420,318 396,362 352,382 Q300,400 248,382 C204,362 180,318 180,258 Z';
const BEARD_D = 'M183,274 C188,330 212,366 248,384 Q300,404 352,384 C388,366 412,330 417,274 C404,318 380,340 352,336 C340,316 260,316 248,336 C220,340 196,318 183,274 Z';

function head(spec, exprKey, look, headFx) {
  const ex = EXPR[exprKey], skin = spec.skin, hr = hair(spec.hair, spec.hairColor);
  setMul(OUT / HK, 1.2);
  let back = hr.back;
  let s = C(183, 276, 20, skin) + C(417, 276, 20, skin) + L('M179,268 Q188,276 181,286', shade(skin, -0.3), 3.2) + L('M421,268 Q412,276 419,286', shade(skin, -0.3), 3.2);
  s += P(HEAD_D, skin);
  if (spec.facial === 'beard') s += P(BEARD_D, spec.facialColor || spec.hairColor);
  s += eyes(ex.eyes, spec.lashes);
  s += L(BROWS[ex.brows], spec.browColor || shade(spec.hairColor === chars.parts.HAIR.blond ? chars.parts.HAIR.brown : spec.hairColor, -0.2), 6);
  s += L('M303,282 L294,304 Q300,311 309,306', shade(skin, -0.42), 3.6);
  s += mouth(ex.mouth);
  if (spec.facial === 'mustache' || spec.facial === 'beard') s += P('M266,310 Q282,296 300,306 Q318,296 334,310 Q318,320 300,313 Q282,320 266,310 Z', spec.facialColor || spec.hairColor, { sw: 4 });
  if (look.glasses) {
    s += R(232, 250, 54, 40, 12, '#FFFFFF', { sw: 4, 'fill-opacity': 0.22 }) + R(314, 250, 54, 40, 12, '#FFFFFF', { sw: 4, 'fill-opacity': 0.22 })
      + L('M286,266 Q300,258 314,266 M232,264 L186,258 M368,264 L414,258', OL, 3.4);
  }
  s += hr.front;
  if (spec.buff.place === 'head') s += buffHead(spec.buff.color);
  if (spec.hat) s += hat();
  if (spec.earring) s += C(185, 304, 6, '#FFD23F', { sw: 3 });
  s += headFx.map((k) => fx(k)).join('');
  setMul(1, 1);
  return { back, front: s };
}

// ---------- body ----------
const SL = [233, 290], SR = [367, 290];
// each arm: d (path), hand [x,y,angle,type,thumbSide], layer back|front|top
const down = (side) => (side < 0 ? { d: 'M233,290 Q200,400 209,512', h: [209, 512, 95, 'fist'], layer: 'back' } : { d: 'M367,290 Q400,400 391,512', h: [391, 512, 85, 'fist'], layer: 'back' });
const POSES = {
  neutral: { L: down(-1), R: down(1) },
  wave: { L: down(-1), R: { d: 'M367,290 Q452,336 450,206', h: [450, 200, -92, 'open', 1], layer: 'back' }, fx: 'wave' },
  celebrate: { L: { d: 'M233,290 Q150,280 158,136', h: [158, 130, -95, 'fist'], layer: 'back' }, R: { d: 'M367,290 Q450,280 442,136', h: [442, 130, -85, 'fist'], layer: 'back' }, fx: 'sparkle' },
  shocked: { L: { d: 'M233,290 L192,364 L229,222', h: [230, 210, -72, 'open', -1], layer: 'top' }, R: { d: 'M367,290 L408,364 L371,222', h: [370, 210, -108, 'open', 1], layer: 'top' }, head: ['shock'] },
  // arms crossed
  hips: { L: { d: 'M233,290 L213,372 L372,352', h: null, layer: 'front' }, R: { d: 'M367,290 L389,378 L258,386', h: [242, 384, 180, 'fist'], layer: 'top' } },
  sad: { L: { d: 'M233,290 Q214,402 224,514', h: [224, 514, 92, 'fist'], layer: 'back' }, R: { d: 'M367,290 Q386,402 376,514', h: [376, 514, 88, 'fist'], layer: 'back' }, tilt: -7 },
  think: { L: { d: 'M233,290 L216,378 L342,382', h: [348, 382, 0, 'fist'], layer: 'front' }, R: { d: 'M367,290 L390,380 L336,254', h: [334, 247, -112, 'fist'], layer: 'top' }, head: ['question'], tilt: 5 },
  scheme: { L: { d: 'M233,290 L208,374 L280,398', h: [287, 400, 10, 'fist'], layer: 'front' }, R: { d: 'M367,290 L392,374 L320,398', h: [313, 400, 170, 'fist'], layer: 'front' }, fx: 'rub' },
  point: { L: down(-1), R: { d: 'M367,290 Q432,322 498,284', h: [503, 281, -24, 'point', 1], layer: 'back' } },
  torch: { L: down(-1), R: { d: 'M367,290 Q428,356 452,424', h: [453, 428, 90, 'fist'], layer: 'front' }, torch: true },
};
const BODY_FX = {
  wave: () => L('M482,170 Q498,200 482,230 M502,154 Q526,200 502,246', OL, 4.5),
  sparkle: () => star4(98, 96, 22) + star4(502, 88, 25) + star4(486, 222, 13) + star4(114, 232, 13),
  rub: () => L('M276,368 L268,356 M300,364 L300,350 M324,368 L332,356', OL, 4.5),
};

const scaled = (inner, x, y, k) => G(inner, { transform: `translate(${x},${y}) scale(${k}) translate(${-x},${-y})` });
function teenHand(x, y, ang, type, skin, ts) {
  const k = 0.7;
  setMul(OUT / k, 1 / k * 0.9);
  const s = scaled(hand(x, y, ang, type, skin, ts), x, y, k);
  setMul(OUT, 1);
  return s;
}

function torchProp(x) {
  // tall bamboo torch standing on the ground
  let s = limb(`M${x},214 L${x},852`, '#C9A15A', 15);
  for (let y = 300; y < 840; y += 96) s += L(`M${x - 7},${y} L${x + 7},${y}`, '#8B6A35', 3.5);
  s += flame(x, 178, 132);
  s += P(`M${x - 36},160 L${x + 36},160 L${x + 19},222 L${x - 19},222 Z`, '#A0692F');
  s += L(`M${x - 29},180 L${x + 29},180 M${x - 24},201 L${x + 24},201 M${x - 10},160 L${x - 5},222 M${x + 10},160 L${x + 5},222`, '#6B4220', 3.5);
  return s;
}

function character(spec0, poseKey, exprKey) {
  const look = LOOK[spec0.id] || {};
  const spec = { ...spec0, ...look };
  const pose = POSES[poseKey];
  const skin = spec.skin, top = spec.top;
  const headFx = [...(pose.head || [])];
  if (exprKey === 'angry') headFx.push('anger');
  if (exprKey === 'sad') headFx.push('tear');
  const hd = head(spec, exprKey, look, headFx);
  setMul(OUT, 1);
  const headG = (inner) => G(inner, { transform: HEAD_T(pose.tilt) });

  const arm = (a) => {
    let s = limb(a.d, skin, 27);
    if (top.type !== 'tank') {
      const m = a.d.match(/^M([\d.]+),([\d.]+)\s*[QL]\s*([\d.]+),([\d.]+)/);
      const sx = +m[1], sy = +m[2], ex2 = +m[3], ey = +m[4];
      const seg = Math.hypot(ex2 - sx, ey - sy);
      const len = Math.min(0.92, (top.type === 'shirt' ? 76 : 46) / seg);
      s += limb(`M${sx},${sy} L${sx + (ex2 - sx) * len},${sy + (ey - sy) * len}`, top.color, 37);
    }
    if (!a.h) return s;
    const [x, y, ang, t, ts] = a.h;
    return s + teenHand(x, y, ang, t, skin, ts);
  };
  const arms = (layer) => ['L', 'R'].filter((k) => pose[k].layer === layer).map((k) => arm(pose[k])).join('');

  let s = E(300, 866, 128, 14, '#000', { stroke: 'none', opacity: 0.14 });
  s += headG(hd.back);
  s += arms('back');
  // legs + shoes
  if (spec.pants) {
  } else {
    s += P('M243,600 L285,600 L277,836 L245,836 Z', skin) + P('M357,600 L315,600 L323,836 L355,836 Z', skin);
    s += L('M258,722 Q266,728 274,722 M326,722 Q334,728 342,722', shade(skin, -0.3), 3);
  }
  const shoe = (x, dir) => {
    const c = spec.pants ? '#5A4030' : '#3F4650';
    return P(`M${x - 22 * dir},822 L${x + 20 * dir},822 L${x + 24 * dir},846 Q${x + 25 * dir},861 ${x + 8 * dir},861 L${x - 44 * dir},861 Q${x - 58 * dir},859 ${x - 50 * dir},846 Q${x - 40 * dir},834 ${x - 22 * dir},822 Z`, c)
      + L(`M${x - 50 * dir},856 L${x + 22 * dir},856`, '#E9E4DA', 4) + (spec.pants ? '' : L(`M${x - 26 * dir},836 L${x - 12 * dir},830 M${x - 34 * dir},844 L${x - 20 * dir},838`, '#E9E4DA', 3));
  };
  // shorts / trousers top
  if (spec.pants) {
    s += P('M224,456 L376,456 L384,580 L366,838 L316,838 L300,548 L284,838 L234,838 L216,580 Z', spec.pants);
    s += L('M262,500 L259,826 M338,500 L341,826', shade(spec.pants, -0.18), 3);
    s += R(224, 456, 152, 20, 4, '#5A4030') + R(290, 455, 20, 22, 3, '#D8B45A', { sw: 3 });
  } else {
    s += P('M224,456 L376,456 L390,634 Q352,642 314,634 L300,536 L286,634 Q248,642 210,634 Z', spec.shorts);
    s += L('M228,478 L372,478', shade(spec.shorts, -0.28), 3.5);
    s += L('M292,480 L288,512 M308,480 L312,512', '#EDE6D6', 3);
    s += R(224, 536, 36, 44, 4, 'none', { sw: 3, stroke: shade(spec.shorts, -0.28) }) + R(340, 536, 36, 44, 4, 'none', { sw: 3, stroke: shade(spec.shorts, -0.28) });
  }
  s += shoe(262, 1) + shoe(338, -1);
  // neck
  s += R(281, 204, 38, 70, 10, skin);
  s += E(300, 240, 20, 9, '#000', { stroke: 'none', opacity: 0.16 });
  // torso
  const torso = 'M248,262 Q300,252 352,262 Q384,270 382,300 L374,466 Q300,478 226,466 L218,300 Q216,270 248,262 Z';
  if (top.type === 'tank') {
    s += P(torso, skin);
    s += P('M258,260 L272,260 Q300,300 328,260 L342,260 Q372,290 380,340 L374,466 Q300,478 226,466 L220,340 Q228,290 258,260 Z', top.color);
  } else {
    s += P(torso, top.color);
    s += P('M274,259 Q300,288 326,259 Z', skin, { stroke: 'none' }) + L('M274,259 Q300,288 326,259', OL, 5);
    if (top.type === 'tee') s += L('M270,262 Q300,296 330,262', shade(top.color, -0.25), 3);
  }
  if (top.stripe) s += P('M220,330 Q300,344 380,330 L379,356 Q300,370 221,356 Z', top.stripe, { sw: 3.5 });
  if (top.type === 'shirt') {
    s += P('M270,258 L300,290 L284,312 Z', shade(top.color, 0.22)) + P('M330,258 L300,290 L316,312 Z', shade(top.color, 0.22));
    [330, 366, 402, 438].forEach((y) => { s += C(300, y, 4, shade(top.color, -0.35), { stroke: 'none' }); });
    s += L('M300,290 L300,468', shade(top.color, -0.3), 3);
    s += R(326, 318, 32, 30, 4, 'none', { sw: 3, stroke: shade(top.color, -0.3) });
  }
  s += P('M356,266 Q380,274 379,300 L372,464 Q352,470 344,468 Z', '#000', { stroke: 'none', opacity: 0.09 });
  if (spec.buff.place === 'neck') {
    setMul(OUT / 0.66, 1);
    s += G(buffNeck(spec.buff.color), { transform: 'translate(300,262) scale(0.66) translate(-300,-392)' });
    setMul(OUT, 1);
  }
  if (pose.torch) s += torchProp(453);
  s += arms('front');
  s += headG(hd.front);
  s += arms('top');
  if (pose.fx) s += BODY_FX[pose.fx]();
  setMul(1, 1);
  return svgDoc(W, H, s);
}

// the shared ten variants + a relaxed arms-crossed pose that only this set has
const TEEN_VARIANTS = [...VARIANTS, ['10-confident', 'hips', 'happy', 'ידיים שלובות, בטוח/ה בעצמו/ה']];

// round portrait
function avatar(spec) {
  const inner = character(spec, 'neutral', 'happy').replace(/^<svg[^>]*>/, '').replace(/<\/svg>$/, '');
  const c = spec.buff.color;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400"><defs><clipPath id="av"><circle cx="200" cy="200" r="182"/></clipPath></defs>`
    + C(200, 200, 186, c, { sw: 12 })
    + `<g clip-path="url(#av)">` + C(200, 200, 182, shade(c, 0.5), { stroke: 'none' }) + `<g transform="translate(200,214) scale(1.2) translate(-300,-160)">${inner}</g></g>`
    + C(200, 200, 186, 'none', { sw: 12 }) + C(200, 200, 176, 'none', { sw: 4, stroke: '#fff', opacity: 0.8 }) + `</svg>`;
}

module.exports = () => {
  const out = [];
  for (const c of chars.CAST) {
    for (const [vid, pose, ex, vhe] of TEEN_VARIANTS) {
      out.push({ dir: `06-characters-teen/${c.id}`, name: vid, w: W, h: H, scale: 1.5, he: `${c.he} – ${vhe} (סגנון בוגר)`, svg: character(c, pose, ex) });
    }
    out.push({ dir: '06-characters-teen/avatars', name: c.id, w: 400, h: 400, scale: 1.5, he: `${c.he} – תמונת פרופיל עגולה (סגנון בוגר)`, svg: avatar(c) });
  }
  return out;
};
