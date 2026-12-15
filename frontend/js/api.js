/*
 * Warstwa komunikacji z backendem.
 *
 * Interfejs klienta (taki sam dla backendu i symulacji):
 *   health()                                    -> Promise<{ ok }>
 *   sendMessage({ sessionId, message }, opts)   -> Promise<ChatResponse>
 *   selectProduct({ sessionId, productId }, opts) -> Promise<ChatResponse>
 *   endSession(sessionId)                       -> Promise<void>
 * opts.onStatus(stage) informuje o etapie pracy: 'analyzing' | 'searching' | 'writing' | 'retrying'.
 *
 * Każdy błąd jest zamieniany na ApiError z jednym z typów:
 *   'network' | 'timeout' | 'llm_unavailable' | 'session_expired' | 'server'
 */
(function () {
  'use strict';

  class ApiError extends Error {
    constructor(type, detail) {
      super(detail || type);
      this.name = 'ApiError';
      this.type = type;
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
    };
  }

  function createHttpApi(cfg) {
    async function request(path, { method = 'POST', body, base = cfg.apiBase } = {}) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), cfg.requestTimeoutMs);
      let res;
      try {
        res = await fetch(base + path, {
          method,
          headers: body ? { 'Content-Type': 'application/json' } : undefined,
          body: body ? JSON.stringify(body) : undefined,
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
      if (res.status === 503 || code === 'llm_unavailable') throw new ApiError('llm_unavailable');
      if (res.status === 404 || res.status === 410 || code === 'session_expired') throw new ApiError('session_expired');
      throw new ApiError('server', `HTTP ${res.status}`);
    }

    return {
      kind: 'api',
      async health() {
        await request(cfg.healthUrl, { method: 'GET', base: '' });
        return { ok: true };
      },
      async sendMessage({ sessionId, message }, { onStatus = () => {} } = {}) {
        onStatus('analyzing');
        return request('/chat', { body: { session_id: sessionId, message } });
      },
      async selectProduct({ sessionId, productId }, { onStatus = () => {} } = {}) {
        onStatus('analyzing');
        return request('/chat', { body: { session_id: sessionId, selected_product_id: productId } });
      },
      async endSession(sessionId) {
        await request(`/session/${encodeURIComponent(sessionId)}`, { method: 'DELETE' });
      },
    };
  }

  // Opakowuje klienta tak, żeby każda odpowiedź była znormalizowana, a każdy błąd był ApiError.
  function withNormalization(client) {
    const wrap = (fn) => async (...args) => {
      try {
        return normalizeResponse(await fn(...args));
      } catch (err) {
        throw err instanceof ApiError ? err : new ApiError('server', String(err));
      }
    };
    return Object.assign({}, client, {
      sendMessage: wrap(client.sendMessage),
      selectProduct: wrap(client.selectProduct),
    });
  }

  function create(cfg) {
    const client = cfg.mode === 'api' ? createHttpApi(cfg) : window.createMockApi(cfg);
    return withNormalization(client);
  }

  window.ApiError = ApiError;
  window.AppApi = { create, normalizeResponse };
})();
