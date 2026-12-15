/*
 * Warstwa komunikacji z backendem.
 *
 * Interfejs klienta (taki sam dla backendu i symulacji):
 *   health()                                      -> Promise<{ ok, modules }>
 *   sendMessage({ sessionId, message }, opts)     -> Promise<ChatResponse>
 *   selectProduct({ sessionId, productId }, opts) -> Promise<ChatResponse>
 *   endSession(sessionId)                         -> Promise<void>
 *   transcribe(blob, opts)                        -> Promise<SttResponse>
 *   synthesize({ text, voice, speed })            -> Promise<{ audio_url, duration_s, cached, speech }>
 * opts.onStatus(stage) informuje o etapie pracy: 'analyzing' | 'searching' | 'retrieving' | 'writing' | 'retrying' | 'transcribing'.
 *
 * Każdy moduł (czat, STT, TTS) może mieć inny tryb: create() składa jednego klienta z części
 * pochodzących z backendu i z symulacji, zgodnie z APP_CONFIG.modes.
 *
 * Każdy błąd jest zamieniany na ApiError z typem z kontraktu API albo jednym z ogólnych:
 *   'network' | 'timeout' | 'server'
 */
(function () {
  'use strict';

  // Kody błędów z kontraktu API (README, sekcja „Błędy”).
  const CONTRACT_ERRORS = new Set([
    'audio_invalid', 'audio_too_short', 'audio_too_long', 'no_speech',
    'text_empty', 'text_too_long', 'session_expired',
    'llm_unavailable', 'stt_unavailable', 'tts_unavailable',
  ]);

  class ApiError extends Error {
    constructor(type, detail) {
      super(detail || type);
      this.name = 'ApiError';
      this.type = type;
      this.detail = detail || '';
    }
  }

  // Uzupełnia brakujące pola, żeby interfejs działał także z niepełną odpowiedzią backendu.
  function normalizeResponse(data) {
    const d = data || {};
    const req = d.requirements || {};
    return {
      reply: typeof d.reply === 'string' ? d.reply : '',
      state: d.state || 'asking',
      requirements: {
        category: req.category ?? null,
        budget_max: req.budget_max ?? null,
        attributes: req.attributes || {},
      },
      missing: Array.isArray(d.missing) ? d.missing : [],
      asking_about: Array.isArray(d.asking_about) ? d.asking_about : [],
      products: Array.isArray(d.products) ? d.products : [],
      selected_product: d.selected_product || null,
      suggestions: Array.isArray(d.suggestions) ? d.suggestions : [],
      failed_attempts: d.failed_attempts ?? 0,
      end_reason: d.end_reason || null,
      timings: d.timings || null,
      sources: Array.isArray(d.sources) ? d.sources.map(normalizeSource).filter(Boolean) : [],
    };
  }

  function normalizeSource(src) {
    if (!src) return null;
    if (typeof src === 'string') return { title: src, section: '', path: src };
    const title = src.title || src.path || src.source || '';
    return title ? { title, section: src.section || '', path: src.path || src.source || '' } : null;
  }

  function normalizeTranscript(data) {
    const d = data || {};
    return {
      text: typeof d.text === 'string' ? d.text.trim() : '',
      language: d.language || null,
      confidence: typeof d.confidence === 'number' ? d.confidence : null,
      duration_s: d.duration_s ?? null,
      processing_ms: d.processing_ms ?? null,
    };
  }

  // audio_url to plik z backendu; speech to tekst dla syntezatora przeglądarki (tylko symulacja).
  function normalizeSpeech(data) {
    const d = data || {};
    return {
      audio_url: typeof d.audio_url === 'string' && d.audio_url ? d.audio_url : null,
      duration_s: d.duration_s ?? null,
      cached: Boolean(d.cached),
      speech: d.speech || null,
    };
  }

  function extensionFor(mime) {
    if (/ogg/.test(mime)) return 'ogg';
    if (/mp4|aac/.test(mime)) return 'm4a';
    if (/wav/.test(mime)) return 'wav';
    return 'webm';
  }

  function createHttpApi(cfg) {
    async function request(path, { method = 'POST', json, form, base = cfg.apiBase, timeoutMs = cfg.requestTimeoutMs, fallback = 'server' } = {}) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      let res;
      try {
        res = await fetch(base + path, {
          method,
          headers: json ? { 'Content-Type': 'application/json' } : undefined,
          body: json ? JSON.stringify(json) : form,
          signal: controller.signal,
        });
      } catch (err) {
        throw new ApiError(err.name === 'AbortError' ? 'timeout' : 'network');
      } finally {
        clearTimeout(timer);
      }

      let payload = null;
      try { payload = res.status === 204 ? null : await res.json(); } catch (_) { payload = null; }

      if (res.ok) return payload;
      const code = payload && payload.error;
      const detail = payload && payload.detail;
      if (CONTRACT_ERRORS.has(code)) throw new ApiError(code, detail);
      if (res.status === 503) throw new ApiError(fallback === 'server' ? 'llm_unavailable' : fallback, detail);
      if (res.status === 404 || res.status === 410) throw new ApiError('session_expired', detail);
      throw new ApiError('server', `HTTP ${res.status}`);
    }

    return {
      kind: 'api',
      async health() {
        const data = await request(cfg.healthUrl, { method: 'GET', base: '', timeoutMs: 5000 });
        return { ok: true, modules: data || {} };
      },
      async sendMessage({ sessionId, message }, { onStatus = () => {} } = {}) {
        onStatus('analyzing');
        return request('/chat', { json: { session_id: sessionId, message } });
      },
      async selectProduct({ sessionId, productId }, { onStatus = () => {} } = {}) {
        onStatus('analyzing');
        return request('/chat', { json: { session_id: sessionId, selected_product_id: productId } });
      },
      async endSession(sessionId) {
        await request(`/session/${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
      },
      async transcribe(blob, { onStatus = () => {} } = {}) {
        onStatus('transcribing');
        const form = new FormData();
        form.append('audio', blob, `nagranie.${extensionFor(blob.type || '')}`);
        return request('/stt', { form, timeoutMs: cfg.sttTimeoutMs, fallback: 'stt_unavailable' });
      },
      async synthesize({ text, voice, speed }) {
        return request('/tts', { json: { text, voice, speed }, timeoutMs: cfg.ttsTimeoutMs, fallback: 'tts_unavailable' });
      },
    };
  }

  const asApiError = (err) => (err instanceof ApiError ? err : new ApiError('server', String(err)));

  function wrap(fn, normalize) {
    return async (...args) => {
      try {
        return normalize(await fn(...args));
      } catch (err) {
        throw asApiError(err);
      }
    };
  }

  function create(cfg) {
    const http = createHttpApi(cfg);
    const mock = window.createMockApi(cfg);
    const pick = (name) => (cfg.modes[name] === 'api' ? http : mock);
    const chat = pick('chat');
    const stt = pick('stt');
    const tts = pick('tts');
    const anyApi = Object.values(cfg.modes).includes('api');

    return {
      modes: Object.assign({}, cfg.modes),
      allMock: !anyApi,
      sendMessage: wrap(chat.sendMessage, normalizeResponse),
      selectProduct: wrap(chat.selectProduct, normalizeResponse),
      endSession: (id) => chat.endSession(id),
      transcribe: wrap(stt.transcribe, normalizeTranscript),
      synthesize: wrap(tts.synthesize, normalizeSpeech),
      async health() {
        try {
          return await (anyApi ? http : mock).health();
        } catch (err) {
          throw asApiError(err);
        }
      },
      // Symulacja błędów (panel ?debug=1) dotyczy tylko modułów w trybie 'mock'.
      debug: mock.debug,
      expireSession: (id) => mock.expireSession(id),
    };
  }

  window.ApiError = ApiError;
  window.AppApi = { create, normalizeResponse, normalizeTranscript, normalizeSpeech };
})();
