/*
 * Dyktowanie wiadomości przez Web Speech API (język polski).
 * Działa w przeglądarkach z rodziny Chrome i Edge; w Chrome rozpoznawanie mowy odbywa się
 * na serwerach Google. Gdy API nie jest dostępne, przycisk mikrofonu pozostaje ukryty.
 */
(function () {
  'use strict';

  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  const ERROR_TEXT = {
    'not-allowed': 'Brak dostępu do mikrofonu. Zezwól na dostęp w przeglądarce albo wpisz wiadomość.',
    'service-not-allowed': 'Brak dostępu do mikrofonu. Zezwól na dostęp w przeglądarce albo wpisz wiadomość.',
    'no-speech': 'Nie usłyszałem nic. Spróbuj jeszcze raz albo wpisz wiadomość.',
    'audio-capture': 'Nie znaleziono mikrofonu. Wpisz wiadomość w polu tekstowym.',
    network: 'Rozpoznawanie mowy wymaga połączenia z internetem. Wpisz wiadomość w polu tekstowym.',
  };

  function createVoiceInput({ onStart, onText, onEnd, onError }) {
    if (!Recognition) return null;

    const rec = new Recognition();
    rec.lang = 'pl-PL';
    rec.interimResults = true;
    rec.continuous = false;
    let active = false;

    rec.onstart = () => { active = true; onStart(); };
    rec.onresult = (event) => {
      const text = Array.from(event.results).map((r) => r[0].transcript).join(' ');
      const final = event.results[event.results.length - 1].isFinal;
      onText(text, final);
    };
    rec.onerror = (event) => {
      if (event.error === 'aborted') return;
      onError(ERROR_TEXT[event.error] || 'Nie udało się rozpoznać mowy. Wpisz wiadomość w polu tekstowym.');
    };
    rec.onend = () => { active = false; onEnd(); };

    return {
      get active() { return active; },
      start() { if (!active) rec.start(); },
      stop() { if (active) rec.stop(); },
    };
  }

  window.AppVoice = { createVoiceInput, supported: Boolean(Recognition) };
})();
