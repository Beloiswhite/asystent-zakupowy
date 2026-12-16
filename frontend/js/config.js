/*
 * Konfiguracja interfejsu.
 *
 * Każdy moduł ma własny tryb:
 *   'mock' – działa w przeglądarce bez backendu (js/mock-api.js),
 *   'api'  – korzysta z backendu FastAPI zgodnie z kontraktem z README.
 * Dzięki temu można np. pokazać prawdziwe rozpoznawanie mowy, zanim powstanie prawdziwy czat.
 *
 * Parametry w adresie strony nadpisują ustawienia:
 *   ?mode=api               – wszystkie moduły przez backend (?mode=mock – wszystkie w symulacji),
 *   ?chat=api&stt=api&tts=mock – tryb osobno dla każdego modułu,
 *   ?debug=1                – panel symulacji błędów i pobierania nagrań.
 */
window.APP_CONFIG = {
  modes: {
    chat: 'mock',   // POST /api/chat, DELETE /api/session/{id}
    stt: 'mock',    // POST /api/stt
    tts: 'mock',    // POST /api/tts
  },
  apiBase: '/api',
  healthUrl: '/health',

  // Backend czeka na Ollama do 30 s i ponawia zapytanie maks. 2 razy, więc limit frontendu musi być dłuższy.
  requestTimeoutMs: 100000,
  sttTimeoutMs: 60000,
  ttsTimeoutMs: 30000,

  // Głosy Piper dostępne w backendzie (L7-A1) i tempo mowy (parametr speed w /api/tts).
  ttsVoices: [
    { id: 'pl_PL-gosia-medium', label: 'Gosia (głos kobiecy)' },
    { id: 'pl_PL-darkman-medium', label: 'Darkman (głos męski)' },
  ],
  ttsSpeeds: [
    { value: 0.85, label: 'Wolniej' },
    { value: 1.0, label: 'Normalnie' },
    { value: 1.15, label: 'Szybciej' },
  ],
  maxTtsChars: 1000,

  maxMessageLength: 500,
  counterVisibleFrom: 400,

  // Nagrywanie: takie same limity jak w backend/app/audio.py.
  minRecordingMs: 500,
  maxRecordingMs: 30000,
  maxRecordingBytes: 5 * 1024 * 1024,

  // Tylko dla symulacji: czas „myślenia” asystenta i wygasanie sesji.
  mockDelayMs: [450, 900],
  sessionTimeoutMs: 30 * 60 * 1000,
};

(function applyUrlOverrides(cfg) {
  const params = new URLSearchParams(window.location.search);
  const valid = (v) => v === 'api' || v === 'mock';
  const all = params.get('mode');
  Object.keys(cfg.modes).forEach((name) => {
    if (valid(all)) cfg.modes[name] = all;
    if (valid(params.get(name))) cfg.modes[name] = params.get(name);
  });
  cfg.debug = params.has('debug');
})(window.APP_CONFIG);
