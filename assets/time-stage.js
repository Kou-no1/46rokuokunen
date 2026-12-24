// Earth history in one day or one year. The scroll track gives each chapter
// room to explore. Only the clock (including its outer ring) measures elapsed time.
const TimeStage = (() => {
  // Each stop links to a room image. The two discoveries also pause on that exact event.
  const chapters = [
    ['earth', 0], ['microbes', 1], ['cambrian', 2], ['pangaea', 3],
    ['dinosaurs', 4], ['kpg', 4], ['human', 5], ['present', 5]
  ];
  const scenes = [
    ['生まれたての地球', 's15-ex-01'],
    ['小さな生命の海', 's15-ex-04'],
    ['生き物が増える海', 's15-ex-07'],
    ['動く大陸', 's15-ex-10'],
    ['恐竜の時代', 's15-ex-13'],
    ['人の時代', 's15-ex-17']
  ];

  const artwork = [...scenes];
  artwork.splice(5, 0, ['小惑星の衝突', 's15-ex-14']);

  function create({ base, mode }, events, { modelAge, format }) {
    const ages = chapters.map(([id]) => id === 'present' ? 0 : modelAge(events.find(e => e.id === id), base));
    const last = ages.length - 1;
    const stops = ages.map((_, i) => i / last);
    function at(position) {
      const p = Math.min(1, Math.max(0, position));
      const i = stops.findLastIndex(stop => stop <= p);
      const t = (p - stops[i]) * last;
      const ma = i === last ? 0 : ages[i] + (ages[i + 1] - ages[i]) * t;
      const [chapter, scene] = chapters[i];
      const event = p === stops[i] ? chapter : null;
      const time = format(ma, mode, base);
      const notice = event === 'kpg' || event === 'human' ? discovery(event, time, mode) : null;
      return { ma, time, progress: 1 - ma / base, chapter, scene, event, notice };
    }
    return { at, stops };
  }

  function discovery(event, time, mode) {
    const parts = time.split(' ');
    const [h, m, s] = parts.pop().split(':').map(Number);
    const date = parts.length ? parts[0] + ' ' : '';
    const clock = (h < 12 ? '午前' : '午後') + (h % 12 || 12) + '時' + m + '分';
    const human = event === 'human';
    return {
      label: human ? '人が あらわれたのは' : '恐竜が いなくなったのは',
      when: date + clock + (human && mode === 'day' ? s + '秒' : '') + 'ごろ'
    };
  }

  const dial = `<svg class="ts-dial" viewBox="0 0 100 100" aria-hidden="true">
    <circle cx="50" cy="50" r="47" fill="#0a101e80" stroke="#fffc" stroke-width="2"/>
    <circle class="ts-elapsed" cx="50" cy="50" r="47" fill="none" stroke="currentColor" stroke-width="4"
      transform="rotate(-90 50 50)" pathLength="1" stroke-dasharray="0 1"/>
    <g stroke="white" stroke-linecap="round" stroke-width="3">
      ${Array.from({length: 12}, (_, i) => `<path transform="rotate(${30*i} 50 50)" d="M50 10v${i%3 ? 3 : 6}"/>`).join('')}
      <path class="ts-hour" d="M50 50V29" stroke-width="6"/>
      <path class="ts-minute" d="M50 50V19" stroke="currentColor" stroke-width="4"/>
    </g>
    <circle cx="50" cy="50" r="4" fill="currentColor"/>
  </svg>`;
  const arrow = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v17m-7-7 7 7 7-7" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function markup({ base, mode, resume }, exhibit) {
    const year = mode === 'year';
    const age = base / 100;
    return `<section class="time-stage" aria-labelledby="ts-title">
      <div class="ts-frame">
        <div class="ts-art">${artwork.map(([, id], i) => {
          const { image, alt, status } = exhibit(id);
          return `<img data-credit="${status === 'diagram-draft' ? '模式図' : 'AIによるイメージ'}" alt="${alt}" src="${image}" ${i ? 'hidden' : 'fetchpriority="high"'}>`;
        }).join('')}</div>
        <div class="ts-header">
          <h1 id="ts-title">
            <svg width="36" height="36" viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <circle cx="18" cy="18" r="12"/><ellipse cx="18" cy="18" rx="18" ry="5" transform="rotate(-32 18 18)"/><circle cx="29" cy="5" r="2" fill="currentColor"/>
            </svg>
            ${age}億年を、1${year ? '年' : '日'}に。
          </h1>
          <button type="button" data-action="guide">先生・保護者</button>
        </div>
        <div class="ts-clock">${dial}<div><span class="ts-date"></span><span class="ts-digits"></span></div></div>
        ${resume ? '<button type="button" class="ts-resume" data-action="resume">つづきから <span aria-hidden="true">›</span></button>' : ''}
        <div class="ts-rail" tabindex="0" role="slider" aria-label="地球の時間" aria-orientation="vertical"
             aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
          <div class="ts-line">
            <span class="ts-thumb" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 26 26" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
              <path d="m6 7 7 6 7-6M6 14l7 6 7-6"/></svg></span>
            <svg class="ts-hint" aria-hidden="true" width="54" height="76" viewBox="0 0 54 76">
              <path d="M16 11C17 5 22 3 27 3h5c8 0 13 6 13 14v16a4 4 0 0 1-8 0v4a4 4 0 0 1-8 0v3a4 4 0 0 1-8 0v-7 19a5 5 0 0 1-10 0V29L8 32c-4 5-10-1-6-6Z" fill="#fff" stroke="#2f2016" stroke-width="2" stroke-linejoin="round"/>
              <path d="m9 64 7 6 7-6" fill="none" stroke="white" stroke-width="3" stroke-linecap="round"/>
            </svg>
          </div>
        </div>
        <div class="ts-bottom">
          <div class="ts-scene">
            <div class="ts-caption"><span class="ts-count"></span><span class="ts-age"></span></div>
            <h2 aria-live="polite"></h2>
            <div class="ts-discovery" role="status"></div>
          </div>
          <div class="ts-finish" hidden>
            <h2>${year ? '12月31日、今の地球へ。' : '1年にしたら、何月何日？'}</h2>
            <p>校庭の100mで、旗を立ててみよう</p>
            <p>人の場所は、ゴールの約${(30000 / base).toFixed(1)}mm手前。</p>
          </div>
          <div class="ts-actions">
            <button class="ts-primary ts-next" type="button">つぎの時代へ ${arrow}</button>
            <button class="${year ? '' : 'ts-primary'}" data-action="stage-replay" data-value="${year ? 'day' : 'year'}" hidden>${year ? 'もう一度 1日で' : '1年でやってみる'}</button>
            <button class="${year ? 'ts-primary' : ''}" data-action="stage-cards" hidden>時代カードで時間を当てる</button>
            <button data-action="stage-zoom" hidden>ズーム・時代ジャンプ</button>
            <button data-action="home" class="ts-more">
              <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                <circle cx="12" cy="12" r="10"/><path d="m16.5 7.5-3 6-6 3 3-6Z" fill="currentColor"/>
              </svg>もっと探検
            </button>
          </div>
        </div>
        <span class="ts-credit">AIによるイメージ</span>
        <dialog class="ts-scale" aria-labelledby="ts-scale-title" aria-describedby="ts-explanation">
          <div aria-hidden="true"><img src="${exhibit(scenes[0][1]).thumbnail}" alt=""><span>${age}億年<br>→</span>${dial}</div>
          <h2 id="ts-scale-title">時間の縮尺</h2>
          <p id="ts-explanation">長い時間を身近な長さに<wbr>縮めて考える。</p>
          <form method="dialog"><button class="ts-primary" id="ts-understood">わかった！</button></form>
        </dialog>
      </div>
    </section>`;
  }

  function mount(root, engine, session, { onFinish, onScaleShown, ageLabel }) {
    const { stops, at } = engine;
    const section = root.querySelector('.time-stage');
    const el = selector => section.querySelector(selector);
    const images = section.querySelectorAll('.ts-art img');
    const rail = el('.ts-rail'), line = el('.ts-line'), next = el('.ts-next');
    const dialog = el('dialog');
    const control = new AbortController();
    const options = { signal: control.signal };
    let step, length, current, dragId, holdUntil = 0, blocked = false;
    const offset = () => Math.round(session.position * length);
    const checkpoints = stops.filter(stop => at(stop).notice);

    function finish() {
      if (!onFinish()) {
        el('.ts-actions .ts-primary:not([hidden])').focus({preventScroll:true});
        return;
      }
      // Paint midnight first. Leave the explanation unread if the player has moved on.
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (control.signal.aborted || current.event !== 'present' || dialog.open) return;
        dialog.showModal();
        onScaleShown();
      }));
    }

    function paint() {
      const point = at(session.position);
      const { scene, time, progress, ma } = point;
      const end = point.event === 'present';
      const parts = time.replace('（現在）', '').split(' ');
      const [h, m, s = '00'] = parts.pop().split(':');
      const angle = (selector, deg) => el(selector).setAttribute('transform', `rotate(${deg} 50 50)`);
      angle('.ts-hour', (+h + m / 60 + s / 3600) * 30);
      angle('.ts-minute', (+m + s / 60) * 6);
      el('.ts-elapsed').setAttribute('stroke-dasharray', `${progress} 1`);
      el('.ts-date').textContent = [parts[0], end ? '現在' : ''].filter(Boolean).join(' ');
      el('.ts-digits').textContent = +h + ':' + m + (scene >= 4 && !end ? ':' + s : '');
      rail.setAttribute('aria-valuenow', Math.round(100 * session.position));
      const afterImpact = point.chapter === 'kpg';
      const title = scenes[scene][0] + (afterImpact && !point.notice ? 'のあと' : '');
      rail.setAttribute('aria-valuetext', title + ' ' + time);
      line.style.setProperty('--position', session.position * 100 + '%');
      el('.ts-hint').toggleAttribute('hidden', session.position > 0);
      el('.ts-age').textContent = ageLabel(point.event === 'cambrian' ? Number(ma.toPrecision(2)) : point.event ? ma : Number(ma.toPrecision(3))).replace(/^約/, 'およそ');
      if (el('.ts-scene h2').textContent !== title) el('.ts-scene h2').textContent = title;
      const art = afterImpact ? 5 : scene === 5 ? 6 : scene;
      if (point.chapter !== current?.chapter) {
        images.forEach((img, i) => { img.hidden = i !== art; });
        // Decode the following exhibit off the input path, before its first paint.
        el('.ts-credit').textContent = images[art].dataset.credit === '模式図'
          ? '模式図（実際の形ではありません）' : images[art].dataset.credit;
        images[art + 1]?.decode().catch(() => {});
        el('.ts-count').textContent = '0' + (scene + 1) + ' / 06';
      }
      if (current?.event !== point.event || !current) {
        const { notice } = point;
        el('.ts-discovery').innerHTML = notice ? `<span>${notice.label}</span><strong>${notice.when}</strong>` : '';
        el('.ts-finish').hidden = !end;
        el('.ts-scene').hidden = next.hidden = end;
        section.querySelectorAll('[data-action^="stage-"]').forEach(btn => { btn.hidden = !end; });
        if (end) finish();
      }
      current = point;
    }

    // Keep fast swipes and long thumb drags from skipping either discovery.
    function move(y, source) {
      if (dialog.open) return;
      const from = offset();
      const bounded = Math.max(0, Math.min(length, Math.round(y)));
      if (from === bounded) return;
      // One wheel event can cover several screens. Show each scene in order.
      const nextStop = (Math.floor(from / step) + 1) * step;
      let target = source === 'scroll' ? Math.min(bounded, nextStop) : bounded;
      for (const stop of checkpoints) {
        const checkpoint = Math.round(stop * length);
        if (from < checkpoint && target >= checkpoint) {
          target = checkpoint;
          if (source === 'drag') blocked = true;
          holdUntil = performance.now() + 600;
          break;
        }
      }
      session.position = target / length;
      paint();
      if (window.scrollY !== target) window.scrollTo(0, target);
    }
    function advance(direction) {
      const here = offset() / step;
      const i = direction > 0 ? Math.floor(here) + 1 : Math.ceil(here) - 1;
      move(i * step, 'step');
    }
    let layoutWidth;
    function resize() {
      const height = el('.ts-frame').offsetHeight;
      // Mobile browser chrome changes height without changing the timeline scale.
      if (layoutWidth === window.innerWidth) {
        section.style.height = height + length + 'px';
        return;
      }
      layoutWidth = window.innerWidth;
      step = Math.max(1, Math.round(height * .48));
      length = step * (stops.length - 1);
      section.style.height = height + length + 'px';
      window.scrollTo(0, offset());
      paint();
    }
    window.addEventListener('resize', resize, options);
    window.addEventListener('scroll', () => {
      const y = Math.round(window.scrollY);
      if (y === offset()) return;
      if ((performance.now() < holdUntil && y > offset()) || dialog.open) window.scrollTo(0, offset());
      else move(y, 'scroll');
    }, options);
    next.addEventListener('click', () => advance(1), options);
    rail.addEventListener('keydown', e => {
      if (['ArrowDown','ArrowRight','PageDown'].includes(e.key)) advance(1);
      else if (['ArrowUp','ArrowLeft','PageUp'].includes(e.key)) advance(-1);
      else if (e.key === 'Home' || e.key === 'End') move(e.key === 'Home' ? 0 : length, 'step');
      else return;
      e.preventDefault();
    }, options);
    function drag(e) {
      if (dragId !== e.pointerId || blocked) return;
      const bounds = line.getBoundingClientRect();
      move((e.clientY - bounds.top) / bounds.height * length, 'drag');
    }
    rail.addEventListener('pointerdown', e => {
      if (!e.isPrimary || e.button !== 0) return;
      dragId = e.pointerId;
      blocked = false;
      rail.setPointerCapture(dragId);
      if (!e.target.closest('.ts-thumb')) drag(e);
    }, options);
    rail.addEventListener('pointermove', drag, options);
    rail.addEventListener('lostpointercapture', () => { dragId = null; }, options);
    dialog.addEventListener('close', () => {
      // A hidden next button cannot regain focus. Preserve focus restored to the slider.
      if (document.activeElement === document.body && current.event === 'present') {
        el('.ts-actions .ts-primary:not([hidden])').focus({preventScroll:true});
      }
    }, options);
    resize();
    return () => control.abort();
  }

  return { create, markup, mount };
})();
