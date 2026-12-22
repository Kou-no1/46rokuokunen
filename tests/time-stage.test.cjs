const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const vm = require('node:vm');

// Use the app's actual data, clock and save reader, stopping before DOM setup.
const read = file => readFileSync(join(__dirname, '..', file), 'utf8');
const source = read('index.html').match(/<script>([\s\S]*?)const root\s*=\s*document\.querySelector/);
assert.ok(source, 'index.html のモデルを読み込めません');
const { SAVE_KEY, fresh, sanitize, EVENTS, COURSES, modelAge, format, eventArt, cardFace, printCards } =
  vm.runInNewContext(source[1] + '\n({ SAVE_KEY, fresh, sanitize, EVENTS, COURSES, modelAge, format, eventArt, cardFace, printCards })');
const restore = raw => sanitize(raw, EVENTS, COURSES);

test('地球と多細胞生物の専用画像をゲームと印刷で使い、月は元の展示を使う', () => {
  assert.equal(eventArt('moon').id, 's15-ex-01');
  for (const id of ['earth', 'multicellular']) {
    const art = eventArt(id);
    for (const file of [art.image, art.thumbnail]) {
      assert.ok(file.includes('/events/' + id));
      assert.equal(readFileSync(join(__dirname, '..', file)).toString('ascii', 8, 12), 'WEBP');
    }
    assert.ok(cardFace(id).includes(art.thumbnail));
    assert.ok(printCards().some(page => page.includes(art.thumbnail)));
    assert.match(art.kind, /イメージ/);
  }
});

test('旧版の保存キー・コース・学習記録と17画面の再開先を保つ', () => {
  assert.equal(SAVE_KEY, 'manabitane.s15.v1');
  const old = {
    v: 1, course: 'six', event: 'kpg', mode: 'year', base: 4540, zoom: 100,
    seen: ['earth', 'kpg'], solved: [2, 4], reflection: '人の時間は短い',
  };
  const views = [
    'home', 'timeline', 'theater', 'cards', 'compare', 'atlas', 'evidence',
    'environment', 'continents', 'life', 'extinctions', 'specimens', 'inquiry',
    'expedition', 'quiz', 'assessment', 'workbook',
  ];
  for (const view of views) {
    const saved = restore({ ...old, view });
    assert.equal(saved.view, view);
    for (const [key, value] of Object.entries(old)) {
      assert.deepEqual(Array.isArray(value) ? [...saved[key]] : saved[key], value, key);
    }
    assert.equal(saved.stageComplete, false);
    assert.equal(saved.scaleSeen, false);
  }
});

test('舞台の完走と縮尺の説明は真偽値だけを復元する', () => {
  for (const key of ['stageComplete', 'scaleSeen']) {
    assert.equal(fresh()[key], false);
    assert.equal(restore({ v: 1, [key]: true })[key], true);
    assert.equal(restore({ v: 1, [key]: 'false' })[key], false);
  }
  assert.equal(restore({ v: 1, view: 'unknown' }).view, fresh().view);
});

const TimeStage = vm.runInNewContext(read('assets/time-stage.js') + '\nTimeStage');
const ids = ['earth', 'microbes', 'cambrian', 'pangaea', 'dinosaurs', 'kpg', 'human', null];
const scenes = [0, 1, 2, 3, 4, 4, 5, 5];

test('46億年の舞台で時計と発見の文が同じ時刻を示す', () => {
  for (const [mode, dino, human] of [
    ['day', ['23:39:20', '午後11時39分ごろ'], ['23:59:54', '午後11時59分54秒ごろ']],
    ['year', ['12月26日 18:18:46', '12月26日 午後6時18分ごろ'], ['12月31日 23:25:43', '12月31日 午後11時25分ごろ']],
  ]) {
    const { at, stops } = TimeStage.create({ base: 4600, mode }, EVENTS, { modelAge, format });
    const notices = [...stops].map(at).filter(point => point.notice);
    assert.deepEqual(notices.map(p => [p.time, p.notice.when]), [dino, human]);
  }
});

for (const base of [4600, 4540]) {
  for (const mode of ['day', 'year']) {
    test(`${base} Ma / ${mode} で6つの景色と時刻が誕生から現在まで連動する`, () => {
      const { stops, at } = TimeStage.create({ base, mode }, EVENTS, { modelAge, format });
      assert.equal(stops.length, ids.length);
      assert.equal(stops[0], 0);
      assert.equal(stops.at(-1), 1);
      ids.forEach((id, i) => {
        const ma = id ? modelAge(EVENTS.find(e => e.id === id), base) : 0;
        const point = at(stops[i]);
        assert.equal(point.scene, scenes[i], id);
        assert.equal(point.ma, ma, id);
        assert.equal(point.time, format(ma, mode, base), id);
        if (!i) return;
        assert.ok(stops[i - 1] < stops[i]);
        const mid = at((stops[i - 1] + stops[i]) / 2);
        assert.ok(at(stops[i - 1]).ma > mid.ma && mid.ma > ma);
        assert.equal(mid.time, format(mid.ma, mode, base));
      });
    });
  }
}


test('場面4と白亜紀末を往復しても同じ場面番号と別の出来事を保つ', () => {
  const { stops, at } = TimeStage.create({ base: 4600, mode: 'day' }, EVENTS, { modelAge, format });
  const dinosaurs = at(stops[4]);
  const kpg = at(stops[5]);
  assert.equal(dinosaurs.scene, 4);
  assert.equal(kpg.scene, 4);
  assert.equal(dinosaurs.event, 'dinosaurs');
  assert.equal(kpg.event, 'kpg');
  assert.deepEqual([at(stops[4]).event, at(stops[5]).event, at(stops[4]).event],
    ['dinosaurs', 'kpg', 'dinosaurs']);
});

test('100m模型は現在をゴールとし人の位置を6.5mm手前とする', () => {
  const human = EVENTS.find(event => event.id === 'human');
  assert.equal((human.ma * 100000 / 4600).toFixed(1), '6.5');
  assert.ok(read('index.html').includes('地球の誕生<span>現在</span>'));
  assert.ok(read('index.html').includes('body.yard-printing #main>:not(#yard-work)'));
});
