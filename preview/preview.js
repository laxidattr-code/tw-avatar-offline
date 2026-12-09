'use strict';
const byId = id => document.getElementById(id);
const hat = byId('hat'), direction = byId('direction'), frame = byId('frame'), play = byId('play');
const motion = byId('motion'), dirPrev = byId('dir-prev'), dirNext = byId('dir-next');
const view = byId('view'), status = byId('status');
const items = {none: null, crown: 1036074, rabbit: 1036077};
const labels = {10:'正面', 12:'左前', 14:'左', 0:'左後ろ', 2:'背面', 4:'右後ろ', 6:'右', 8:'右前'};
const zoomOut = byId('zoom-out'), zoomReset = byId('zoom-reset'), zoomIn = byId('zoom-in');
const defaultZoom = 2, minZoom = 1, maxZoom = 4, zoomStep = 0.5;
const character = byId('character'), search = byId('search');
const names = ['ルシアン','ボリス','マキシミン','シベリン','ジョシュア','ランジエ','イサック','ミラ','ティチエル','イスピン','ナヤトレイ','アナイス','クロエ','ベンヤ','イソレット','ロアミニ','ノクターン','リーチェ','イェフネン'];
const cards = [...document.querySelectorAll('[data-hat]')];
let pose, timer = null, index, zoom = defaultZoom, activeChar = 0, available = new Set();

function filterCards() {
  const query = search.value.normalize('NFKC').trim().toLowerCase();
  for (const card of cards) {
    card.hidden = !available.has(card.dataset.hat) || !card.textContent.normalize('NFKC').toLowerCase().includes(query);
    card.setAttribute('aria-pressed', String(card.dataset.hat === hat.value));
  }
  byId('empty').hidden = cards.some(card => !card.hidden);
}

async function selectCharacter(ci) {
  stop();
  character.disabled = true;
  status.textContent = 'キャラクターの素材を読み込み中…';
  try {
    const data = await TW.loadChar(ci);
    const keys = Object.keys(items).filter(key => items[key] === null || data.byId[items[key]]);
    const poses = [0, 14, 1].flatMap(m => keys.map(key => makePose(ci, m, 10, key)));
    for (const p of poses) await TW.prepare(p);
    const body = index.chars[ci].body;
    if (!TW.S.anims[body] || !TW.compose(poses[0], 0).length) throw Error('キャラ本体の画像が不足しています');
    activeChar = ci;
    available = new Set(keys);
    if (!available.has(hat.value)) hat.value = 'none';
    view.setAttribute('aria-label', `${names[ci] ?? data.name}のアバタープレビュー`);
    filterCards();
    choose();
    status.textContent = 'ローカル素材で描画中';
    status.dataset.kind = 'ready';
  } catch (e) {
    character.value = String(activeChar);
    status.textContent = `キャラクターを表示できません: ${e.message}`;
    status.dataset.kind = 'error';
  } finally {
    character.disabled = false;
  }
}

function setZoom(next) {
  if (!pose) return;
  zoom = Math.min(maxZoom, Math.max(minZoom, next));
  zoomReset.textContent = `${zoom}×`;
  zoomOut.disabled = zoom === minZoom;
  zoomIn.disabled = zoom === maxZoom;
  draw();
}

function savePng() {
  const link = document.createElement('a');
  link.href = view.toDataURL('image/png');
  const filePrefix = activeChar === 0 ? 'lucian' : `tw-char-${activeChar}`;
  link.download = `${filePrefix}-${hat.value}-m${pose.motion}-d${pose.dir}-f${frame.value}.png`;
  link.click();
}

function draw() {
  const tick = Number(frame.value);
  TW.render(view, pose, tick, {scale: zoom});
  byId('tick').value = String(tick);
}

function stop() {
  if (timer !== null) clearInterval(timer);
  timer = null;
  play.textContent = '再生';
  play.setAttribute('aria-pressed', 'false');
}

function makePose(ci, m, dir, key) {
  const item = items[key];
  return {char:ci, motion:m, dir, hair:index.chars[ci].default_hair, dye:0,
    items:item ? [item] : [], hairMode:'all', hidden:new Set(), cdye:null, bdye:null,
    eye:0, eyeDye:-1, lip:false, lipDye:-1, weaponFx:true};
}

function choose() {
  stop();
  pose = makePose(activeChar, Number(motion.value), Number(direction.value), hat.value);
  frame.max = String(TW.maxDuration(pose));
  frame.value = '0';
  play.disabled = Number(frame.max) < 1;
  frame.disabled = play.disabled;
  draw();
}

async function boot() {
  try {
    index = await TW.load('/data/');
    character.replaceChildren(...index.chars.map(c => new Option(names[c.idx] ?? c.name, String(c.idx))));
    character.addEventListener('change', () => selectCharacter(Number(character.value)));
    for (const d of index.dir_order) direction.add(new Option(labels[d] ?? String(d), String(d)));
    direction.value = '10';
    hat.addEventListener('change', choose);
    direction.addEventListener('change', choose);
    motion.addEventListener('change', choose);
    const stepDirection = amount => {
      direction.selectedIndex = (direction.selectedIndex + amount + direction.length) % direction.length;
      choose();
    };
    dirPrev.addEventListener('click', () => stepDirection(1));
    dirNext.addEventListener('click', () => stepDirection(-1));
    zoomOut.addEventListener('click', () => setZoom(zoom - zoomStep));
    zoomIn.addEventListener('click', () => setZoom(zoom + zoomStep));
    zoomReset.addEventListener('click', () => setZoom(defaultZoom));
    view.addEventListener('dblclick', () => setZoom(defaultZoom));
    view.addEventListener('wheel', event => {
      if (!pose || !event.deltaY || event.ctrlKey) return;
      event.preventDefault();
      setZoom(zoom - Math.sign(event.deltaY) * zoomStep);
    }, {passive:false});
    byId('save-png').addEventListener('click', savePng);
    frame.addEventListener('input', () => { stop(); draw(); });
    play.addEventListener('click', () => {
      if (timer !== null) { stop(); return; }
      play.textContent = '停止';
      play.setAttribute('aria-pressed', 'true');
      timer = setInterval(() => {
        frame.value = String((Number(frame.value) + 1) % (Number(frame.max) + 1));
        draw();
      }, 45);
    });
    await selectCharacter(0);
    if (!pose) return;
    for (const card of cards) {
      const id = items[card.dataset.hat];
      if (id) {
        const icon = await TW.itemIcon(0, id);
        if (icon) card.querySelector('.icon').append(icon);
      }
      card.addEventListener('click', () => {
        if (!available.has(card.dataset.hat)) return;
        hat.value = card.dataset.hat;
        filterCards();
        choose();
      });
      card.disabled = false;
    }
    search.addEventListener('input', filterCards);
    choose();
    search.disabled = direction.disabled = motion.disabled = dirPrev.disabled = dirNext.disabled = false;
    zoomOut.disabled = zoomReset.disabled = zoomIn.disabled = byId('save-png').disabled = false;
    status.textContent = 'ローカル素材で描画中';
    status.dataset.kind = 'ready';
  } catch (e) {
    status.textContent = `プレビューを開けません: ${e.message}`;
    status.dataset.kind = 'error';
  }
}
boot();
