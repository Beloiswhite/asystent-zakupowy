/*
 * Konfiguracja interfejsu.
 *
 * mode: 'mock' – rozmowa jest symulowana w przeglądarce (js/mock-api.js), backend nie jest potrzebny;
 *       'api'  – interfejs łączy się z backendem FastAPI zgodnie z kontraktem z README.
 *
 * Parametry w adresie strony nadpisują ustawienia:
 *   ?mode=api   – użyj prawdziwego backendu,
 *   ?mode=mock  – użyj symulacji,
 *   ?debug=1    – pokaż panel symulacji błędów (tylko w trybie mock).
 */
window.APP_CONFIG = {
  mode: 'mock',
  apiBase: '/api',
  healthUrl: '/health',

  // Backend czeka na Ollama do 30 s i ponawia zapytanie maks. 2 razy, więc limit frontendu musi być dłuższy.
  requestTimeoutMs: 100000,

  maxMessageLength: 500,
  counterVisibleFrom: 400,

  // Tylko dla symulacji: czas „myślenia” asystenta i wygasanie sesji.
  mockDelayMs: [450, 900],
  sessionTimeoutMs: 30 * 60 * 1000,
};
