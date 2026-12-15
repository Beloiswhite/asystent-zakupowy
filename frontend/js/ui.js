/*
 * Warstwa widoku: tworzy i aktualizuje elementy interfejsu.
 * Nie zna logiki rozmowy ani API – dostaje dane i funkcje obsługi zdarzeń z app.js.
 * Tekst od użytkownika i z backendu jest zawsze wstawiany jako textContent (ochrona przed XSS).
 */
(function () {
  'use strict';

  const { productIllustration, ICONS, hydrate } = window.AppIcons;

  const CATEGORY_LABELS = { sluchawki: 'Słuchawki', buty: 'Buty sportowe', laptopy: 'Laptopy' };
  const ATTR_LABELS = {
    typ: 'Typ', lacznosc: 'Łączność', kolor: 'Kolor', rozmiar: 'Rozmiar',
    przeznaczenie: 'Przeznaczenie', ekran: 'Ekran', ram: 'Pamięć RAM', budget_max: 'Budżet',
  };
  // Forma „dowolny” zgodna z rodzajem gramatycznym parametru.
  const ANY_FORMS = { lacznosc: 'dowolna', przeznaczenie: 'dowolne' };
  const ANY = 'dowolny';

  const STAGES = {
    analyzing: 'Analizuję wiadomość…',
    searching: 'Szukam w katalogu…',
    writing: 'Przygotowuję propozycje…',
    retrying: 'Model nie odpowiada, ponawiam…',
    transcribing: 'Rozpoznaję mowę…',
    retrieving: 'Szukam w bazie wiedzy…',
  };

  const els = {};
  let previousReceipt = {};

  // ---------- narzędzia ----------

  function h(tag, props, ...children) {
    const node = document.createElement(tag);
    const p = props || {};
    if (p.className) node.className = p.className;
    if (p.text != null) node.textContent = p.text;
    if (p.html != null) node.innerHTML = p.html; // tylko dla zaufanych SVG z icons.js
    if (p.attrs) Object.entries(p.attrs).forEach(([k, v]) => { if (v != null && v !== false) node.setAttribute(k, v === true ? '' : v); });
    if (p.on) Object.entries(p.on).forEach(([evt, fn]) => node.addEventListener(evt, fn));
    children.flat().forEach((c) => { if (c != null) node.append(c); });
    return node;
  }

  const priceFmt = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN', maximumFractionDigits: 0 });
  const priceFmtExact = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN', minimumFractionDigits: 2 });
  const timeFmt = new Intl.DateTimeFormat('pl-PL', { hour: '2-digit', minute: '2-digit' });
  const dateFmt = new Intl.DateTimeFormat('pl-PL', { dateStyle: 'short', timeStyle: 'short' });

  const formatPrice = (n, exact) => (exact ? priceFmtExact : priceFmt).format(n);
  const labelOf = (key) => ATTR_LABELS[key] || key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ');

  function valueLabel(key, value) {
    if (value === ANY) return ANY_FORMS[key] || ANY;
    if (key === 'rozmiar') return String(value).includes('–') ? `rozmiary ${value}` : `rozmiar ${value}`;
    return String(value);
  }

  const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- inicjalizacja ----------

  function init() {
    Object.assign(els, {
      log: document.getElementById('chat-log'),
      scroller: document.getElementById('chat-scroll'),
      status: document.getElementById('status'),
      statusText: document.querySelector('#status .status__text'),
      suggestions: document.getElementById('suggestions'),
      input: document.getElementById('composer-input'),
      send: document.getElementById('send-btn'),
      hint: document.getElementById('composer-hint'),
      composer: document.getElementById('composer'),
      endedBar: document.getElementById('ended-bar'),
      receipt: document.getElementById('receipt'),
      receiptSummary: document.getElementById('receipt-summary'),
      endBtn: document.getElementById('end-btn'),
      mic: document.getElementById('mic-btn'),
      recbar: document.getElementById('recbar'),
      recbarLabel: document.getElementById('recbar-label'),
      recbarTime: document.getElementById('recbar-time'),
      recbarMeter: document.getElementById('recbar-meter'),
      recCancel: document.getElementById('rec-cancel-btn'),
    });
    hydrate(document);
  }

  // ---------- przewijanie ----------

  function scrollToLatest(node) {
    const behavior = reduceMotion() ? 'auto' : 'smooth';
    const sc = els.scroller;
    if (node && node.offsetHeight > sc.clientHeight * 0.8) {
      const top = node.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 16;
      sc.scrollTo({ top, behavior });
    } else {
      sc.scrollTo({ top: sc.scrollHeight, behavior });
    }
  }

  // ---------- wiadomości ----------

  function lastMessage() {
    const items = els.log.querySelectorAll('.msg:not(.msg--typing)');
    return items[items.length - 1] || null;
  }

  function addMessage({ role, text, kind = 'normal', title }) {
    const prev = lastMessage();
    const continued = prev && prev.dataset.role === role && !prev.classList.contains('divider');
    const li = h('li', {
      className: `msg msg--${role}${kind !== 'normal' ? ` msg--${kind}` : ''}${continued ? ' msg--cont' : ''}`,
      attrs: { 'data-role': role },
    });

    if (role === 'assistant') {
      li.append(h('span', { className: 'msg__avatar', html: ICONS.logo, attrs: { 'aria-hidden': 'true' } }));
    }

    const body = h('div', { className: 'msg__body' });
    const bubble = h('div', { className: 'msg__bubble' });
    if (role === 'assistant') bubble.prepend(h('span', { className: 'visually-hidden', text: 'Asystent: ' }));
    else bubble.prepend(h('span', { className: 'visually-hidden', text: 'Ty: ' }));

    if (kind === 'error' || kind === 'warn' || kind === 'hint') {
      bubble.append(h('span', { className: 'msg__icon', html: kind === 'hint' ? ICONS.info : ICONS.alert, attrs: { 'aria-hidden': 'true' } }));
    }
    const content = h('div', { className: 'msg__content' });
    if (title) content.append(h('p', { className: 'msg__title', text: title }));
    if (text) content.append(h('p', { className: 'msg__text', text }));
    bubble.append(content);
    body.append(bubble);

    const meta = h('p', { className: 'msg__meta' }, h('time', { text: timeFmt.format(new Date()) }));
    body.append(meta);
    li.append(body);
    els.log.append(li);
    scrollToLatest(li);
    return { li, body, bubble, meta, content };
  }

  function markUnsent(msg, unsent) {
    if (!msg) return;
    msg.li.classList.toggle('msg--unsent', unsent);
    let flag = msg.meta.querySelector('.msg__flag');
    if (unsent && !flag) {
      flag = h('span', { className: 'msg__flag', text: 'Nie wysłano' });
      msg.meta.append(flag);
    } else if (!unsent && flag) {
      flag.remove();
    }
  }

  // Dodatki (karty, przyciski) trafiają przed godzinę, żeby godzina zamykała wiadomość.
  function appendExtra(container, node) {
    const meta = container.querySelector(':scope > .msg__meta');
    container.insertBefore(node, meta);
  }

  function addActions(container, actions) {
    const row = h('div', { className: 'msg__actions' });
    actions.forEach((a) => {
      row.append(h('button', {
        className: `btn ${a.primary ? 'btn--primary' : 'btn--ghost'} btn--small`,
        text: a.label,
        attrs: { type: 'button' },
        on: { click: a.onClick },
      }));
    });
    appendExtra(container, row);
    return row;
  }

  function addTyping(stage) {
    const li = h('li', { className: 'msg msg--assistant msg--typing', attrs: { 'data-role': 'assistant', 'aria-hidden': 'true' } });
    li.append(h('span', { className: 'msg__avatar', html: ICONS.logo }));
    const text = h('span', { className: 'typing__text', text: STAGES[stage] || STAGES.analyzing });
    const bubble = h('div', { className: 'msg__bubble typing' },
      h('span', { className: 'typing__dots' }, h('i'), h('i'), h('i')),
      text);
    li.append(h('div', { className: 'msg__body' }, bubble));
    els.log.append(li);
    scrollToLatest(li);
    return {
      update(nextStage) { text.textContent = STAGES[nextStage] || text.textContent; },
      remove() { li.remove(); },
    };
  }

  function addDivider(text) {
    const li = h('li', { className: 'msg divider', attrs: { 'data-role': 'divider' } }, h('span', { text }));
    els.log.append(li);
    return li;
  }

  function clearLog() {
    els.log.replaceChildren();
  }

  // ---------- produkty ----------

  function productMedia(p, className) {
    const media = h('div', { className });
    if (p.image) media.append(h('img', { attrs: { src: p.image, alt: p.name, loading: 'lazy' } }));
    else media.innerHTML = productIllustration(p);
    return media;
  }

  function attributeList(p) {
    const list = h('ul', { className: 'product__attrs', attrs: { 'aria-label': 'Parametry' } });
    Object.entries(p.attributes || {}).forEach(([k, v]) => {
      if (v != null && v !== '') list.append(h('li', { text: valueLabel(k, v) }));
    });
    return list;
  }

  function addProducts(container, products, onSelect) {
    const section = h('div', { className: 'products', attrs: { role: 'list', 'aria-label': 'Proponowane produkty' } });
    const cards = new Map();

    products.forEach((p, i) => {
      const button = h('button', {
        className: `btn ${i === 0 ? 'btn--primary' : 'btn--outline'} product__choose`,
        text: 'Wybieram',
        attrs: { type: 'button', 'aria-label': `Wybieram ${p.name}` },
      });
      const card = h('article', { className: `product${i === 0 ? ' product--top' : ''}`, attrs: { role: 'listitem' } },
        productMedia(p, 'product__media'),
        i === 0 ? h('p', { className: 'product__badge', text: 'Najlepsze dopasowanie' }) : null,
        h('div', { className: 'product__head' },
          h('h3', { className: 'product__name', text: p.name }),
          p.rating ? h('p', { className: 'product__rating', text: `ocena ${String(p.rating).replace('.', ',')}/5` }) : null),
        h('p', { className: 'product__price' }, h('span', { className: 'tag', text: formatPrice(p.price) })),
        attributeList(p),
        p.reason ? h('p', { className: 'product__reason', text: p.reason }) : null,
        p.description ? h('details', { className: 'product__more' },
          h('summary', { text: 'Opis produktu' }),
          h('p', { text: p.description })) : null,
        button);
      button.addEventListener('click', () => onSelect(p));
      cards.set(p.id, { card, button });
      section.append(card);
    });

    appendExtra(container, section);
    scrollToLatest(container.closest('.msg'));

    return {
      setLocked(locked) {
        if (section.classList.contains('products--decided')) return;
        cards.forEach(({ button }) => { button.disabled = locked; });
      },
      retire() {
        section.classList.add('products--decided', 'products--stale');
        cards.forEach(({ button }) => { button.disabled = true; });
      },
      markSelected(id) {
        section.classList.add('products--decided');
        cards.forEach(({ card, button }, key) => {
          const chosen = key === id;
          card.classList.toggle('product--chosen', chosen);
          button.disabled = true;
          if (chosen) button.textContent = 'Wybrano';
        });
      },
    };
  }

  function addSelection(container, product) {
    const card = h('div', { className: 'selection' },
      productMedia(product, 'selection__media'),
      h('div', { className: 'selection__info' },
        h('h3', { className: 'selection__name' }, h('span', { className: 'selection__check', html: ICONS.check, attrs: { 'aria-hidden': 'true' } }), product.name),
        h('p', { className: 'selection__price' }, h('span', { className: 'tag', text: formatPrice(product.price) })),
        attributeList(product)));
    appendExtra(container, card);
    scrollToLatest(container.closest('.msg'));
    return card;
  }

  // ---------- źródła odpowiedzi z bazy wiedzy ----------

  function addSources(container, sources) {
    const list = h('ul', { className: 'sources__list' });
    sources.forEach((src) => {
      const section = (src.section || '').split(' › ').filter((part) => part !== src.title).join(' › ');
      list.append(h('li', { className: 'sources__item', attrs: { title: src.path || null } },
        h('span', { className: 'sources__title', text: src.title }),
        section ? h('span', { className: 'sources__section', text: ` › ${section}` }) : null));
    });
    const box = h('div', { className: 'sources', attrs: { role: 'note', 'aria-label': 'Źródła odpowiedzi' } },
      h('p', { className: 'sources__label', text: 'Na podstawie:' }), list);
    appendExtra(container, box);
    return box;
  }

  // ---------- podpowiedzi ----------

  function renderSuggestions(list, onPick) {
    els.suggestions.replaceChildren();
    (list || []).slice(0, 4).forEach((item) => {
      const label = typeof item === 'string' ? item : item.label;
      els.suggestions.append(h('button', {
        className: 'chip', text: label, attrs: { type: 'button' },
        on: { click: () => onPick(item) },
      }));
    });
  }

  function setSuggestionsDisabled(disabled) {
    els.suggestions.querySelectorAll('button').forEach((b) => { b.disabled = disabled; });
  }

  // ---------- paragon z wymaganiami ----------

  function receiptLine(key, label, valueText, state, changed) {
    const line = h('div', { className: `line line--${state}${changed ? ' line--updated' : ''}` },
      h('dt', { text: label }),
      h('dd', { text: valueText }));
    if (state === 'asking') line.append(h('span', { className: 'visually-hidden', text: ' (asystent o to pyta)' }));
    return line;
  }

  function renderReceipt({ requirements, missing = [], askingAbout = [], found = 0, selected = null, startedAt }) {
    const paper = h('div', { className: 'receipt__paper' });
    paper.append(h('div', { className: 'receipt__head' },
      h('p', { className: 'receipt__title', text: 'Twoje wymagania' }),
      h('p', { className: 'receipt__date', text: dateFmt.format(startedAt || new Date()) })));

    const req = requirements || {};
    const current = {};

    if (!req.category) {
      paper.append(h('p', { className: 'receipt__empty', text: 'Tu pojawi się lista tego, czego szukasz. Asystent uzupełnia ją w trakcie rozmowy.' }));
      els.receiptSummary.textContent = 'puste';
    } else {
      const lines = h('dl', { className: 'receipt__lines' });
      const catLabel = CATEGORY_LABELS[req.category] || req.category;
      current.category = catLabel;
      lines.append(receiptLine('category', 'Kategoria', catLabel, 'filled', previousReceipt.category !== catLabel));

      Object.entries(req.attributes || {}).forEach(([key, value]) => {
        let state;
        let text;
        if (value != null && value !== ANY) { state = 'filled'; text = valueLabel(key, value).replace(/^rozmiar /, ''); }
        else if (value === ANY || !missing.includes(key)) { state = 'any'; text = ANY_FORMS[key] || ANY; }
        else { state = askingAbout.includes(key) ? 'asking' : 'pending'; text = '?'; }
        current[key] = text;
        const changed = state === 'filled' && previousReceipt[key] !== text;
        lines.append(receiptLine(key, labelOf(key), text, state, changed));
      });
      paper.append(lines);

      let budgetText;
      let budgetState = 'filled';
      if (req.budget_max != null) budgetText = `do ${formatPrice(req.budget_max, true)}`;
      else if (missing.includes('budget_max')) { budgetText = '?'; budgetState = askingAbout.includes('budget_max') ? 'asking' : 'pending'; }
      else { budgetText = 'bez limitu'; budgetState = 'any'; }
      current.budget = budgetText;
      const total = h('dl', { className: `receipt__total line--${budgetState}${budgetState === 'filled' && previousReceipt.budget !== budgetText ? ' line--updated' : ''}` },
        h('dt', { text: 'Budżet' }), h('dd', { text: budgetText }));
      paper.append(total);

      let note = '';
      if (askingAbout.length) note = `Asystent pyta o: ${askingAbout.map((k) => labelOf(k).toLowerCase()).join(', ')}`;
      else if (missing.length) note = `Brakuje: ${missing.map((k) => labelOf(k).toLowerCase()).join(', ')}`;
      else if (found) note = `Znalezione propozycje: ${found}`;
      if (note) paper.append(h('p', { className: 'receipt__note', text: note }));

      if (selected) {
        paper.append(h('p', { className: 'receipt__stamp' },
          h('span', { text: 'Wybrano' }),
          h('strong', { text: `${selected.name}, ${formatPrice(selected.price)}` })));
      }

      const parts = [catLabel];
      if (req.budget_max != null) parts.push(`do ${formatPrice(req.budget_max)}`);
      els.receiptSummary.textContent = parts.join(', ') + (missing.length ? `, brakuje: ${missing.length}` : '');
    }

    previousReceipt = current;
    els.receipt.replaceChildren(paper);
  }

  function resetReceiptMemory() { previousReceipt = {}; }

  // ---------- status, pole wiadomości ----------

  const STATUS_TEXT = {
    demo: 'Tryb demonstracyjny',
    ready: 'Gotowy',
    busy: STAGES.analyzing,
    listening: 'Nagrywam… mów teraz',
    transcribing: STAGES.transcribing,
    speaking: 'Odtwarzam odpowiedź…',
    offline: 'Brak połączenia z serwerem',
    error: 'Asystent niedostępny',
    ended: 'Rozmowa zakończona',
  };

  function setStatus(kind, text) {
    els.status.dataset.state = kind;
    els.statusText.textContent = text || STATUS_TEXT[kind] || '';
  }

  // source pozwala odróżnić podpowiedzi o długości wiadomości (znikają przy edycji) od pozostałych.
  function setHint(text, tone, source) {
    els.hint.textContent = text || '';
    els.hint.dataset.tone = tone || '';
    els.hint.dataset.source = source || '';
  }

  function setEnded(ended) {
    els.composer.hidden = ended;
    els.suggestions.hidden = ended;
    els.hint.hidden = ended;
    els.endedBar.hidden = !ended;
    els.endBtn.disabled = ended;
  }

  // ---------- odtwarzanie ----------

  const SPEAK_LABELS = {
    idle: ['Odsłuchaj', 'Odsłuchaj odpowiedź'],
    loading: ['Przygotowuję…', 'Przygotowuję nagranie odpowiedzi'],
    playing: ['Zatrzymaj', 'Zatrzymaj odtwarzanie'],
    error: ['Odsłuchaj', 'Odtwarzanie się nie udało, spróbuj ponownie'],
  };

  function addSpeakButton(msg, onClick) {
    const label = h('span', { text: SPEAK_LABELS.idle[0] });
    const icon = h('span', { className: 'speak__icon', html: ICONS.speaker, attrs: { 'aria-hidden': 'true' } });
    const button = h('button', {
      className: 'speak', attrs: { type: 'button', 'aria-label': SPEAK_LABELS.idle[1] }, on: { click: onClick },
    }, icon, label);
    msg.meta.append(button);
    return {
      el: button,
      setState(state) {
        const [text, aria] = SPEAK_LABELS[state] || SPEAK_LABELS.idle;
        label.textContent = text;
        button.setAttribute('aria-label', aria);
        button.dataset.state = state;
        button.setAttribute('aria-busy', String(state === 'loading'));
        icon.innerHTML = state === 'playing' ? ICONS.stop : ICONS.speaker;
      },
    };
  }

  function renderVoiceSettings({ voices, speeds, prefs, onChange }) {
    const auto = document.getElementById('tts-auto');
    const select = document.getElementById('tts-voice');
    const speedBox = document.getElementById('tts-speed');
    auto.checked = Boolean(prefs.auto);
    select.replaceChildren(...voices.map((v) => h('option', { text: v.label, attrs: { value: v.id, selected: v.id === prefs.voice } })));
    speedBox.querySelectorAll('label').forEach((n) => n.remove());
    speeds.forEach((sp) => {
      speedBox.append(h('label', { className: 'segmented__option' },
        h('input', { attrs: { type: 'radio', name: 'tts-speed', value: String(sp.value), checked: sp.value === prefs.speed } }),
        h('span', { text: sp.label })));
    });
    const read = () => ({
      auto: auto.checked,
      voice: select.value,
      speed: Number((speedBox.querySelector('input:checked') || {}).value || 1),
    });
    [auto, select].forEach((el) => el.addEventListener('change', () => onChange(read())));
    speedBox.addEventListener('change', () => onChange(read()));
  }

  // ---------- nagrywanie ----------

  const METER_BARS = 14;
  const clock = (ms) => {
    const sec = Math.floor(ms / 1000);
    return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`;
  };

  function buildMeter() {
    if (els.recbarMeter.childElementCount) return;
    for (let i = 0; i < METER_BARS; i += 1) els.recbarMeter.append(h('i'));
  }

  // mode: 'idle' | 'recording' | 'transcribing'
  function setRecording(mode, { maxMs } = {}) {
    buildMeter();
    const recording = mode === 'recording';
    const busy = mode !== 'idle';
    els.composer.classList.toggle('composer--recording', busy);
    els.recbar.hidden = !busy;
    els.recbar.dataset.mode = mode;
    els.recbarLabel.textContent = recording ? 'Nagrywanie' : STAGES.transcribing;
    els.recbarTime.hidden = !recording;
    els.recbarMeter.hidden = !recording;
    els.recCancel.hidden = !recording;
    if (recording) {
      els.recbarTime.textContent = `0:00 / ${clock(maxMs || 30000)}`;
      els.recbarTime.dataset.max = clock(maxMs || 30000);
      setLevel(0);
    }
    els.mic.classList.toggle('icon-btn--live', recording);
    els.mic.setAttribute('aria-pressed', String(recording));
    els.mic.setAttribute('aria-label', recording ? 'Zakończ nagrywanie i rozpoznaj mowę' : 'Nagraj wiadomość głosową');
    els.mic.innerHTML = recording ? ICONS.stop : ICONS.mic;
    els.mic.disabled = mode === 'transcribing';
  }

  function setRecordingTime(ms) {
    els.recbarTime.textContent = `${clock(ms)} / ${els.recbarTime.dataset.max || '0:30'}`;
  }

  function setLevel(level) {
    const lit = Math.round(level * METER_BARS);
    Array.from(els.recbarMeter.children).forEach((bar, i) => bar.classList.toggle('on', i < lit));
  }

  function autosize() {
    const el = els.input;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }

  window.AppUI = {
    init, els, h, STAGES, formatPrice, valueLabel, labelOf, CATEGORY_LABELS,
    addMessage, markUnsent, addActions, addTyping, addDivider, clearLog,
    addProducts, addSelection, addSources, renderSuggestions, setSuggestionsDisabled,
    renderReceipt, resetReceiptMemory, addSpeakButton, renderVoiceSettings, setStatus, setHint, setEnded, setRecording, setRecordingTime, setLevel,
    autosize, scrollToLatest,
  };
})();
