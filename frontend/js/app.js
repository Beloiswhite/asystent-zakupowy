/*
 * Sterowanie rozmową: łączy widok (ui.js) z klientem API (api.js / mock-api.js).
 * Przebieg odpowiada schematom blokowym z README (schemat ogólny i warianty 1–4).
 */
(function () {
  'use strict';

  const cfg = window.APP_CONFIG;
  const params = new URLSearchParams(window.location.search);
  if (params.get('mode') === 'api' || params.get('mode') === 'mock') cfg.mode = params.get('mode');

  const UI = window.AppUI;
  const api = window.AppApi.create(cfg);
  const READY = cfg.mode === 'mock' ? 'demo' : 'ready';

  const GREETING = 'Cześć! Pomogę Ci wybrać słuchawki, buty sportowe albo laptopa. Napisz, czego szukasz i ile chcesz wydać.';
  const STARTERS = ['Słuchawki do 200 zł', 'Buty do biegania, rozmiar 42', 'Laptop do nauki do 3000 zł'];

  const ERRORS = {
    network: { status: 'offline', title: 'Brak połączenia z serwerem', text: 'Sprawdź, czy serwer działa, i spróbuj ponownie. Twoja wiadomość nie zginęła.' },
    timeout: { status: 'offline', title: 'Serwer nie odpowiedział na czas', text: 'Spróbuj ponownie za chwilę. Twoja wiadomość nie zginęła.' },
    llm_unavailable: { status: 'error', title: 'Asystent jest chwilowo niedostępny', text: 'Model językowy nie odpowiada. Historia rozmowy i Twoje wymagania zostały zachowane.' },
    server: { status: 'error', title: 'Błąd po stronie serwera', text: 'Spróbuj ponownie. Jeśli błąd się powtórzy, zacznij nową rozmowę.' },
  };

  const state = {
    sessionId: null,
    startedAt: null,
    busy: false,
    ended: false,
    baseStatus: READY,
    requirements: null,
    missing: [],
    askingAbout: [],
    found: 0,
    selected: null,
    productsView: null,
    pendingError: null,
  };

  let els;
  let voice = null;

  const newId = () => {
    try { if (window.crypto && crypto.randomUUID) return crypto.randomUUID(); } catch (_) { /* brak bezpiecznego kontekstu */ }
    return `s-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  };

  // ---------- paragon ----------

  function renderReceipt() {
    UI.renderReceipt({
      requirements: state.requirements,
      missing: state.missing,
      askingAbout: state.askingAbout,
      found: state.found,
      selected: state.selected,
      startedAt: state.startedAt,
    });
    els.receipt.classList.toggle('receipt--closed', state.ended);
  }

  function requirementsSummary() {
    const req = state.requirements;
    if (!req || !req.category) return '';
    const parts = [(UI.CATEGORY_LABELS[req.category] || req.category).toLowerCase()];
    if (req.budget_max != null) parts.push(`do ${UI.formatPrice(req.budget_max)}`);
    Object.entries(req.attributes || {}).forEach(([k, v]) => {
      if (v != null && v !== 'dowolny') parts.push(UI.valueLabel(k, v));
    });
    return parts.join(', ');
  }

  // ---------- start i koniec rozmowy ----------

  function startConversation({ keepLog = false } = {}) {
    if (state.sessionId && !state.ended) api.endSession(state.sessionId).catch(() => {});
    if (state.productsView) state.productsView.retire();

    Object.assign(state, {
      sessionId: newId(), startedAt: new Date(), busy: false, ended: false,
      requirements: null, missing: [], askingAbout: [], found: 0, selected: null,
      productsView: null, pendingError: null,
    });

    if (keepLog) UI.addDivider('Nowe wyszukiwanie');
    else UI.clearLog();

    UI.resetReceiptMemory();
    renderReceipt();
    UI.setEnded(false);
    UI.setHint('');
    UI.addMessage({ role: 'assistant', text: GREETING });
    UI.renderSuggestions(STARTERS, pickSuggestion);
    UI.setStatus(state.baseStatus);
    updateComposer();
    els.input.focus();
  }

  function enterEnded(statusText) {
    state.ended = true;
    state.busy = false;
    if (voice && voice.active) voice.stop();
    if (state.productsView) state.productsView.retire();
    UI.renderSuggestions([]);
    UI.setEnded(true);
    UI.setStatus('ended', statusText);
    renderReceipt();
    document.getElementById('ended-new-btn').focus();
  }

  async function finish(reason) {
    if (state.ended || state.busy) return;
    try { await api.endSession(state.sessionId); } catch (_) { /* rozmowa kończy się lokalnie także bez odpowiedzi serwera */ }
    let text;
    if (reason === 'done' && state.selected) {
      text = `Dziękuję za rozmowę! Twój wybór: ${state.selected.name} za ${UI.formatPrice(state.selected.price)}.`;
    } else {
      const summary = requirementsSummary();
      text = summary ? `Zakończono rozmowę. Zebrane wymagania: ${summary}.` : 'Zakończono rozmowę.';
    }
    UI.addMessage({ role: 'assistant', text });
    enterEnded();
  }

  // ---------- okno potwierdzenia ----------

  function confirmDialog({ title, text, confirmLabel }) {
    const dialog = document.getElementById('end-dialog');
    document.getElementById('end-dialog-title').textContent = title;
    document.getElementById('end-dialog-text').textContent = text;
    document.getElementById('end-dialog-confirm').textContent = confirmLabel;
    return new Promise((resolve) => {
      dialog.addEventListener('close', () => resolve(dialog.returnValue === 'confirm'), { once: true });
      dialog.returnValue = 'cancel';
      dialog.showModal();
    });
  }

  async function askToEnd() {
    if (state.ended) return;
    const ok = await confirmDialog({
      title: 'Zakończyć rozmowę?',
      text: 'Zebrane wymagania zostaną usunięte. Nową rozmowę możesz zacząć w każdej chwili.',
      confirmLabel: 'Zakończ rozmowę',
    });
    if (ok) finish('user');
  }

  async function askToRestart() {
    const hasProgress = state.requirements && state.requirements.category && !state.ended;
    if (hasProgress) {
      const ok = await confirmDialog({
        title: 'Zacząć nową rozmowę?',
        text: 'Obecna rozmowa i zebrane wymagania zostaną usunięte.',
        confirmLabel: 'Zacznij od nowa',
      });
      if (!ok) return;
    }
    startConversation();
  }

  // ---------- wysyłanie ----------

  function setBusy(busy) {
    state.busy = busy;
    UI.setSuggestionsDisabled(busy);
    if (state.productsView) state.productsView.setLocked(busy);
    updateComposer();
  }

  function retirePendingError() {
    if (!state.pendingError) return;
    state.pendingError.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    state.pendingError = null;
  }

  async function run(action) {
    retirePendingError();
    setBusy(true);
    UI.setStatus('busy');
    const typing = UI.addTyping('analyzing');
    try {
      const response = await action.call({
        onStatus: (stage) => {
          typing.update(stage);
          UI.setStatus('busy', UI.STAGES[stage]);
        },
      });
      typing.remove();
      UI.markUnsent(action.userMsg, false);
      state.baseStatus = READY;
      setBusy(false);
      handleResponse(response);
      if (!state.ended) UI.setStatus(state.baseStatus);
    } catch (err) {
      typing.remove();
      setBusy(false);
      handleError(err, action);
    }
  }

  function submitText(raw) {
    if (state.busy || state.ended) return;
    const text = raw.trim();
    if (!text) {
      UI.setHint('Napisz, czego szukasz, np. „słuchawki do 200 zł”.', 'info');
      els.input.focus();
      return;
    }
    if (raw.length > cfg.maxMessageLength) return;

    els.input.value = '';
    UI.autosize();
    UI.setHint('');
    const userMsg = UI.addMessage({ role: 'user', text });
    run({
      userMsg,
      call: (opts) => api.sendMessage({ sessionId: state.sessionId, message: text }, opts),
    });
  }

  function pickSuggestion(item) {
    submitText(typeof item === 'string' ? item : item.label);
  }

  function selectProduct(product) {
    if (state.busy || state.ended) return;
    const userMsg = UI.addMessage({ role: 'user', text: `Wybieram ${product.name}` });
    run({
      userMsg,
      call: (opts) => api.selectProduct({ sessionId: state.sessionId, productId: product.id }, opts),
    });
  }

  // ---------- odpowiedzi ----------

  function handleResponse(r) {
    // po zakończeniu backend czyści sesję, ale paragon pokazuje ostatni stan wymagań
    if (r.state !== 'ended') state.requirements = r.requirements;
    state.missing = r.missing;
    state.askingAbout = r.asking_about;

    let suggestions = r.suggestions;
    let msg;

    switch (r.state) {
      case 'recommending': {
        msg = UI.addMessage({ role: 'assistant', text: r.reply });
        if (state.productsView) state.productsView.retire();
        state.found = r.products.length;
        state.selected = null;
        state.productsView = UI.addProducts(msg.body, r.products, selectProduct);
        break;
      }
      case 'no_results':
        state.found = 0;
        UI.addMessage({ role: 'assistant', kind: 'warn', text: r.reply });
        break;
      case 'out_of_scope':
        UI.addMessage({ role: 'assistant', kind: 'hint', text: r.reply });
        break;
      case 'selected': {
        msg = UI.addMessage({ role: 'assistant', text: r.reply });
        state.selected = r.selected_product;
        if (r.selected_product) {
          UI.addSelection(msg.body, r.selected_product);
          if (state.productsView) state.productsView.markSelected(r.selected_product.id);
        }
        const next = UI.addMessage({ role: 'assistant', text: 'Szukasz czegoś jeszcze?' });
        const row = UI.addActions(next.body, [
          { label: 'Nowe wyszukiwanie', primary: true, onClick: () => { row.querySelectorAll('button').forEach((b) => { b.disabled = true; }); startConversation({ keepLog: true }); } },
          { label: 'Zakończ', onClick: () => { row.querySelectorAll('button').forEach((b) => { b.disabled = true; }); finish('done'); } },
        ]);
        suggestions = [];
        break;
      }
      case 'ended':
        UI.addMessage({ role: 'assistant', kind: r.end_reason === 'failed_attempts' ? 'warn' : 'normal', text: r.reply });
        enterEnded(r.end_reason === 'failed_attempts' ? 'Wyszukiwanie przerwane' : undefined);
        return;
      default:
        UI.addMessage({ role: 'assistant', text: r.reply });
    }

    UI.renderSuggestions(suggestions, pickSuggestion);
    renderReceipt();
  }

  function handleError(err, action) {
    const type = (err && err.type) || 'server';
    UI.markUnsent(action.userMsg, true);

    if (type === 'session_expired') {
      const m = UI.addMessage({
        role: 'assistant', kind: 'error', title: 'Sesja wygasła',
        text: 'Minęło 30 minut bez aktywności, więc dane rozmowy zostały usunięte.',
      });
      UI.addActions(m.body, [{ label: 'Nowa rozmowa', primary: true, onClick: () => startConversation() }]);
      enterEnded('Sesja wygasła');
      return;
    }

    const copy = ERRORS[type] || ERRORS.server;
    state.baseStatus = copy.status;
    UI.renderSuggestions([]);
    UI.setStatus(copy.status);
    const m = UI.addMessage({ role: 'assistant', kind: 'error', title: copy.title, text: copy.text });
    UI.addActions(m.body, [
      { label: 'Spróbuj ponownie', primary: true, onClick: () => { m.li.remove(); state.pendingError = null; run(action); } },
      { label: 'Zakończ rozmowę', onClick: askToEnd },
    ]);
    state.pendingError = m.li;
  }

  // ---------- pole wiadomości ----------

  function updateComposer() {
    const raw = els.input.value;
    const over = raw.length > cfg.maxMessageLength;
    els.send.disabled = state.busy || state.ended || !raw.trim() || over;
    if (over) {
      UI.setHint(`Wiadomość jest za długa: ${raw.length} z ${cfg.maxMessageLength} znaków. Skróć ją, żeby wysłać.`, 'error');
    } else if (raw.length >= cfg.counterVisibleFrom) {
      UI.setHint(`${raw.length} z ${cfg.maxMessageLength} znaków`, 'muted');
    } else if (els.hint.dataset.tone === 'error' || els.hint.dataset.tone === 'muted') {
      UI.setHint('');
    }
  }

  function bindComposer() {
    els.composer.addEventListener('submit', (e) => {
      e.preventDefault();
      submitText(els.input.value);
    });
    els.input.addEventListener('input', () => {
      UI.autosize();
      updateComposer();
    });
    els.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        submitText(els.input.value);
      }
    });
  }

  // ---------- głos ----------

  function bindVoice() {
    voice = window.AppVoice.createVoiceInput({
      onStart: () => {
        UI.setMicActive(true);
        UI.setStatus('listening');
        UI.setHint('');
      },
      onText: (text) => {
        els.input.value = text;
        UI.autosize();
        updateComposer();
      },
      onEnd: () => {
        UI.setMicActive(false);
        if (!state.busy) UI.setStatus(state.ended ? 'ended' : state.baseStatus);
        if (els.input.value.trim()) {
          UI.setHint('Sprawdź tekst i naciśnij „Wyślij”.', 'info');
          els.input.focus();
        }
      },
      onError: (text) => UI.setHint(text, 'error'),
    });
    if (!voice) return;
    els.mic.hidden = false;
    els.mic.addEventListener('click', () => (voice.active ? voice.stop() : voice.start()));
  }

  // ---------- pozostałe elementy ----------

  function bindChrome() {
    document.getElementById('new-chat-btn').addEventListener('click', askToRestart);
    document.getElementById('ended-new-btn').addEventListener('click', () => startConversation());
    els.endBtn.addEventListener('click', askToEnd);

    const side = document.getElementById('side');
    const toggle = document.getElementById('receipt-toggle');
    toggle.addEventListener('click', () => {
      const open = toggle.getAttribute('aria-expanded') !== 'true';
      toggle.setAttribute('aria-expanded', String(open));
      side.classList.toggle('side--open', open);
    });
  }

  function bindDebug() {
    if (!params.has('debug') || api.kind !== 'mock') return;
    const panel = document.getElementById('debug-panel');
    panel.hidden = false;
    panel.querySelectorAll('[data-debug]').forEach((box) => {
      box.addEventListener('change', () => { api.debug[box.dataset.debug] = box.checked; });
    });
    document.getElementById('debug-expire').addEventListener('click', () => api.expireSession(state.sessionId));
  }

  async function checkHealth() {
    try {
      await api.health();
      state.baseStatus = READY;
    } catch (_) {
      state.baseStatus = 'offline';
    }
    if (!state.busy && !state.ended) UI.setStatus(state.baseStatus);
  }

  function init() {
    UI.init();
    els = UI.els;
    bindComposer();
    bindVoice();
    bindChrome();
    bindDebug();
    startConversation();
    checkHealth();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
