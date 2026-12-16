/*
 * Sterowanie rozmową: łączy widok (ui.js) z klientem API (api.js / mock-api.js).
 * Przebieg odpowiada schematom blokowym z README (schemat ogólny i warianty 1–4).
 */
(function () {
  'use strict';

  const cfg = window.APP_CONFIG;
  const UI = window.AppUI;
  const api = window.AppApi.create(cfg);
  const READY = cfg.modes.chat === 'mock' ? 'demo' : 'ready';

  const GREETING = 'Cześć! Pomogę Ci wybrać słuchawki, buty sportowe albo laptopa. Napisz albo powiedz, czego szukasz i ile chcesz wydać.';
  const STARTERS = ['Słuchawki do 200 zł', 'Buty do biegania, rozmiar 42', 'Laptop do nauki do 3000 zł', 'Ile mam dni na zwrot?'];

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
    recording: false,
    transcribing: false,
    lastRecording: null,
  };

  const MIC_ERRORS = {
    unsupported: 'Ta przeglądarka nie obsługuje nagrywania. Wpisz wiadomość w polu tekstowym.',
    permission_denied: 'Brak zgody na mikrofon. Zezwól na dostęp w ustawieniach przeglądarki albo wpisz wiadomość.',
    no_microphone: 'Nie znaleziono mikrofonu. Podłącz mikrofon albo wpisz wiadomość.',
    microphone_busy: 'Mikrofon jest używany przez inny program. Zamknij go i spróbuj ponownie.',
    too_short: 'Nagranie było za krótkie. Naciśnij mikrofon, powiedz całe zdanie i naciśnij go ponownie.',
    too_large: 'Nagranie jest za duże. Powiedz krócej, maksymalnie 30 sekund.',
    recording_failed: 'Nagrywanie się nie udało. Spróbuj ponownie albo wpisz wiadomość.',
  };

  const STT_ERRORS = {
    no_speech: 'Nie usłyszałem mowy. Mów bliżej mikrofonu i spróbuj ponownie.',
    audio_too_short: 'Nagranie było za krótkie. Powiedz całe zdanie.',
    audio_too_long: 'Nagranie jest za długie. Zmieść się w 30 sekundach.',
    audio_invalid: 'Nie udało się odczytać nagrania. Nagraj je jeszcze raz.',
    stt_unavailable: 'Rozpoznawanie mowy jest chwilowo niedostępne. Wpisz wiadomość w polu tekstowym.',
    network: 'Brak połączenia z serwerem, nagranie nie zostało rozpoznane. Spróbuj ponownie albo wpisz wiadomość.',
    timeout: 'Rozpoznawanie trwało zbyt długo. Nagraj krótszą wiadomość albo ją wpisz.',
    server: 'Błąd serwera przy rozpoznawaniu mowy. Spróbuj ponownie.',
  };

  const TTS_ERRORS = {
    tts_unavailable: 'Synteza mowy jest chwilowo niedostępna. Odpowiedź możesz przeczytać w rozmowie.',
    text_too_long: 'Ta odpowiedź jest za długa, żeby przeczytać ją na głos.',
    text_empty: 'Ta wiadomość nie ma tekstu do przeczytania.',
    network: 'Brak połączenia z serwerem, odpowiedź nie została odczytana.',
    timeout: 'Przygotowanie nagrania trwało zbyt długo. Spróbuj ponownie.',
    server: 'Błąd serwera przy syntezie mowy. Spróbuj ponownie.',
    blocked: 'Przeglądarka zablokowała automatyczne odtwarzanie. Naciśnij „Odsłuchaj” przy odpowiedzi.',
    playback: 'Nie udało się odtworzyć nagrania. Spróbuj ponownie.',
  };

  const PREFS_KEY = 'asystent-zakupowy:glos';

  let els;
  let recorder = null;
  let player = null;
  let prefs = loadPrefs();
  const spoken = new Map();      // id wiadomości -> { text, control }
  const speechCache = new Map(); // głos|tempo|tekst -> źródło dźwięku
  let speakToken = 0;
  let messageSeq = 0;

  function loadPrefs() {
    const defaults = { auto: false, voice: cfg.ttsVoices[0].id, speed: 1.0 };
    try {
      const saved = JSON.parse(window.localStorage.getItem(PREFS_KEY) || 'null');
      if (!saved) return defaults;
      return {
        auto: Boolean(saved.auto),
        voice: cfg.ttsVoices.some((v) => v.id === saved.voice) ? saved.voice : defaults.voice,
        speed: cfg.ttsSpeeds.some((sp) => sp.value === saved.speed) ? saved.speed : defaults.speed,
      };
    } catch (_) {
      return defaults;
    }
  }

  function savePrefs() {
    try { window.localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); } catch (_) { /* tryb prywatny itp. */ }
  }

  // Wiadomość asystenta; każda poza komunikatami o błędach dostaje przycisk „Odsłuchaj”.
  function addAssistant(opts) {
    const msg = UI.addMessage(Object.assign({ role: 'assistant' }, opts));
    const text = [opts.title, opts.text].filter(Boolean).join('. ');
    if (text && opts.kind !== 'error') {
      messageSeq += 1;
      const id = `m${messageSeq}`;
      const control = UI.addSpeakButton(msg, () => toggleSpeak(id));
      spoken.set(id, { text, control });
      msg.speakId = id;
    }
    return msg;
  }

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
    stopSpeaking();
    if (!keepLog) spoken.clear();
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
    addAssistant({ text: GREETING });
    UI.renderSuggestions(STARTERS, pickSuggestion);
    UI.setStatus(state.baseStatus);
    updateComposer();
    els.input.focus();
  }

  function enterEnded(statusText) {
    state.ended = true;
    state.busy = false;
    if (recorder && recorder.active) recorder.cancel();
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
    stopSpeaking();
    const farewell = addAssistant({ text });
    enterEnded();
    autoRead(farewell);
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
    if (busy && recorder && recorder.active) recorder.cancel();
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
    stopSpeaking();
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

  // ---------- czasy etapów (panel testowy) ----------

  const lastTimings = {};

  function showTimings(values) {
    if (!cfg.debug) return;
    Object.entries(values || {}).forEach(([key, ms]) => { if (typeof ms === 'number') lastTimings[key] = ms; });
    const line = Object.entries(lastTimings).map(([key, ms]) => `${key}: ${Math.round(ms)} ms`).join(', ');
    document.getElementById('debug-timings').textContent = line ? `Ostatnie czasy: ${line}` : '';
  }

  // ---------- odpowiedzi ----------

  function autoRead(msg) {
    if (prefs.auto && msg && msg.speakId) speak(msg.speakId);
  }

  function handleResponse(r) {
    showTimings(r.timings);
    // po zakończeniu backend czyści sesję, ale paragon pokazuje ostatni stan wymagań
    if (r.state !== 'ended') state.requirements = r.requirements;
    state.missing = r.missing;
    state.askingAbout = r.asking_about;

    let suggestions = r.suggestions;
    let msg;
    let reply;

    switch (r.state) {
      case 'recommending': {
        msg = addAssistant({ text: r.reply });
        reply = msg;
        if (state.productsView) state.productsView.retire();
        state.found = r.products.length;
        state.selected = null;
        state.productsView = UI.addProducts(msg.body, r.products, selectProduct);
        break;
      }
      case 'no_results':
        state.found = 0;
        reply = addAssistant({ kind: 'warn', text: r.reply });
        break;
      case 'out_of_scope':
        reply = addAssistant({ kind: 'hint', text: r.reply });
        break;
      case 'answering':
        reply = addAssistant({ kind: r.sources.length ? 'normal' : 'hint', text: r.reply });
        if (r.sources.length) UI.addSources(reply.body, r.sources);
        break;
      case 'selected': {
        msg = addAssistant({ text: r.reply });
        reply = msg;
        state.selected = r.selected_product;
        if (r.selected_product) {
          UI.addSelection(msg.body, r.selected_product);
          if (state.productsView) state.productsView.markSelected(r.selected_product.id);
        }
        const next = addAssistant({ text: 'Szukasz czegoś jeszcze?' });
        const row = UI.addActions(next.body, [
          { label: 'Nowe wyszukiwanie', primary: true, onClick: () => { row.querySelectorAll('button').forEach((b) => { b.disabled = true; }); startConversation({ keepLog: true }); } },
          { label: 'Zakończ', onClick: () => { row.querySelectorAll('button').forEach((b) => { b.disabled = true; }); finish('done'); } },
        ]);
        suggestions = [];
        break;
      }
      case 'ended':
        reply = addAssistant({ kind: r.end_reason === 'failed_attempts' ? 'warn' : 'normal', text: r.reply });
        enterEnded(r.end_reason === 'failed_attempts' ? 'Wyszukiwanie przerwane' : undefined);
        autoRead(reply);
        return;
      default:
        reply = addAssistant({ text: r.reply });
    }

    UI.renderSuggestions(suggestions, pickSuggestion);
    renderReceipt();
    autoRead(reply);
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
    const m = addAssistant({ kind: 'error', title: copy.title, text: copy.text });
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
    const voiceBusy = state.recording || state.transcribing;
    els.send.disabled = state.busy || state.ended || voiceBusy || !raw.trim() || over;
    els.mic.disabled = state.busy || state.ended || state.transcribing;
    if (over) {
      UI.setHint(`Wiadomość jest za długa: ${raw.length} z ${cfg.maxMessageLength} znaków. Skróć ją, żeby wysłać.`, 'error', 'length');
    } else if (raw.length >= cfg.counterVisibleFrom) {
      UI.setHint(`${raw.length} z ${cfg.maxMessageLength} znaków`, 'muted', 'length');
    } else if (els.hint.dataset.source === 'length') {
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
      if (els.hint.dataset.source === 'voice') UI.setHint('');
      updateComposer();
    });
    els.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        submitText(els.input.value);
      }
    });
  }

  // ---------- głos: odtwarzanie odpowiedzi ----------

  function stopSpeaking() {
    speakToken += 1;
    spoken.forEach((rec) => { if (rec.control.el.dataset.state === 'loading') rec.control.setState('idle'); });
    if (player) player.stop();
  }

  function toggleSpeak(id) {
    if (player && player.currentId === id) { stopSpeaking(); return; }
    speak(id);
  }

  async function speak(id) {
    const rec = spoken.get(id);
    if (!rec || !player) return;
    stopSpeaking();
    const myToken = speakToken;
    rec.control.setState('loading');
    const key = `${prefs.voice}|${prefs.speed}|${rec.text}`;
    try {
      let source = speechCache.get(key);
      if (!source) {
        const result = await api.synthesize({ text: rec.text, voice: prefs.voice, speed: prefs.speed });
        source = result.audio_url ? { url: result.audio_url } : result.speech ? { speech: result.speech } : null;
        if (!source) throw new window.ApiError('tts_unavailable');
        speechCache.set(key, source);
      }
      if (myToken !== speakToken) return;
      await player.play(source, id);
    } catch (err) {
      if (myToken !== speakToken) return;
      rec.control.setState('error');
      UI.setHint(TTS_ERRORS[err.type] || TTS_ERRORS.server, 'error', 'voice');
    }
  }

  function bindPlayer() {
    player = window.AppPlayer.createPlayer({
      onState: (playerState, id) => {
        const rec = spoken.get(id);
        if (rec) rec.control.setState(playerState);
        if (playerState === 'playing') UI.setStatus('speaking');
        else restoreStatus();
      },
      onError: (code) => UI.setHint(TTS_ERRORS[code] || TTS_ERRORS.playback, 'error', 'voice'),
    });
    UI.renderVoiceSettings({
      voices: cfg.ttsVoices,
      speeds: cfg.ttsSpeeds,
      prefs,
      onChange: (next) => {
        const turnedOff = prefs.auto && !next.auto;
        prefs = next;
        savePrefs();
        if (turnedOff) stopSpeaking();
      },
    });
  }

  // ---------- głos: nagrywanie i rozpoznawanie mowy ----------

  function restoreStatus() {
    if (state.busy) return;
    if (state.recording) { UI.setStatus('listening'); return; }
    if (player && player.currentId !== null) { UI.setStatus('speaking'); return; }
    UI.setStatus(state.ended ? 'ended' : state.baseStatus);
  }

  function setVoiceMode(mode) {
    state.recording = mode === 'recording';
    state.transcribing = mode === 'transcribing';
    UI.setRecording(mode, { maxMs: cfg.maxRecordingMs });
    UI.setSuggestionsDisabled(mode !== 'idle' || state.busy);
    updateComposer();
  }

  function insertTranscript(text) {
    const current = els.input.value.trim();
    els.input.value = current ? `${current} ${text}` : text;
    UI.autosize();
    updateComposer();
    els.input.focus();
    const end = els.input.value.length;
    els.input.setSelectionRange(end, end);
  }

  async function transcribe(blob) {
    setVoiceMode('transcribing');
    UI.setStatus('transcribing');
    try {
      const result = await api.transcribe(blob);
      showTimings({ stt: result.processing_ms });
      if (!result.text) {
        UI.setHint(STT_ERRORS.no_speech, 'error', 'voice');
        return;
      }
      insertTranscript(result.text);
      const unsure = result.confidence != null && result.confidence < 0.6;
      UI.setHint(unsure
        ? 'Rozpoznanie może być niedokładne. Popraw tekst, jeśli trzeba, i naciśnij „Wyślij”.'
        : 'Sprawdź rozpoznany tekst i naciśnij „Wyślij”.', unsure ? 'warn' : 'info', 'voice');
    } catch (err) {
      UI.setHint(STT_ERRORS[err.type] || STT_ERRORS.server, 'error', 'voice');
    } finally {
      setVoiceMode('idle');
      restoreStatus();
    }
  }

  function bindVoice() {
    if (!window.AppRecorder.supported) return;
    recorder = window.AppRecorder.createRecorder({
      minMs: cfg.minRecordingMs,
      maxMs: cfg.maxRecordingMs,
      maxBytes: cfg.maxRecordingBytes,
      onStart: () => {
        setVoiceMode('recording');
        UI.setStatus('listening');
        UI.setHint('Mów teraz. Naciśnij przycisk ponownie, żeby zakończyć, albo Esc, żeby anulować.', 'muted', 'voice');
      },
      onTick: (ms) => UI.setRecordingTime(ms),
      onLevel: (level) => UI.setLevel(level),
      onCancel: () => {
        setVoiceMode('idle');
        restoreStatus();
        UI.setHint('Nagrywanie anulowane.', 'muted', 'voice');
      },
      onError: (code) => {
        setVoiceMode('idle');
        restoreStatus();
        UI.setHint(MIC_ERRORS[code] || MIC_ERRORS.recording_failed, 'error', 'voice');
      },
      onStop: ({ blob }) => {
        state.lastRecording = blob;
        const download = document.getElementById('debug-download');
        if (download) download.disabled = false;
        transcribe(blob);
      },
    });

    els.mic.hidden = false;
    els.mic.addEventListener('click', () => {
      if (recorder.active) { recorder.stop(); return; }
      if (state.busy || state.ended || state.transcribing) return;
      stopSpeaking();
      recorder.start();
    });
    els.recCancel.addEventListener('click', () => recorder.cancel());
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && recorder.active) {
        e.preventDefault();
        recorder.cancel();
      } else if (e.key === 'Escape' && player && player.currentId !== null && !document.querySelector('dialog[open]')) {
        stopSpeaking();
      }
    });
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

  // Który moduł w trybie symulacji obsługuje dany przełącznik panelu testowego.
  const DEBUG_SCOPE = {
    failNetwork: ['chat', 'stt', 'tts'], failLlm: ['chat'], failStt: ['stt'], noSpeech: ['stt'], failTts: ['tts'], slow: ['chat', 'stt', 'tts'],
  };
  const MODULE_NAMES = { chat: 'czat', stt: 'rozpoznawanie mowy', tts: 'synteza mowy' };

  function bindDebug() {
    if (!cfg.debug) return;
    const panel = document.getElementById('debug-panel');
    panel.hidden = false;
    document.getElementById('debug-modes').textContent = Object.entries(api.modes)
      .map(([name, mode]) => `${MODULE_NAMES[name] || name}: ${mode === 'api' ? 'backend' : 'symulacja'}`).join(', ');

    panel.querySelectorAll('[data-debug]').forEach((box) => {
      const scope = DEBUG_SCOPE[box.dataset.debug] || [];
      box.disabled = !scope.some((name) => api.modes[name] === 'mock');
      box.addEventListener('change', () => { api.debug[box.dataset.debug] = box.checked; });
    });
    const expire = document.getElementById('debug-expire');
    expire.disabled = api.modes.chat !== 'mock';
    expire.addEventListener('click', () => api.expireSession(state.sessionId));

    // Zapis nagrania na dysk: przydatne do zbierania nagrań testowych dla rozpoznawania mowy.
    document.getElementById('debug-download').addEventListener('click', () => {
      if (!state.lastRecording) return;
      const ext = /ogg/.test(state.lastRecording.type) ? 'ogg' : /mp4/.test(state.lastRecording.type) ? 'm4a' : 'webm';
      const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
      const link = document.createElement('a');
      link.href = URL.createObjectURL(state.lastRecording);
      link.download = `nagranie-${stamp}.${ext}`;
      document.body.append(link);
      link.click();
      setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
    });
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
    bindPlayer();
    bindVoice();
    bindChrome();
    bindDebug();
    startConversation();
    checkHealth();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
