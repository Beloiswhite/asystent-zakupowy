/*
 * Odtwarzanie odpowiedzi głosowych (zadanie L7-B2).
 *
 * Źródło dźwięku to plik WAV z /api/tts (pole audio_url) albo, w trybie symulacji,
 * syntezator mowy przeglądarki (speechSynthesis). Naraz gra tylko jedno nagranie:
 * nowe odtwarzanie zatrzymuje poprzednie.
 *
 * Błędy przekazywane do onError:
 *   'blocked'        – przeglądarka zablokowała automatyczne odtwarzanie (brak kliknięcia),
 *   'playback'       – pliku nie udało się pobrać lub odtworzyć,
 *   'tts_unavailable'– brak syntezatora w przeglądarce (tryb symulacji).
 */
(function () {
  'use strict';

  function pickBrowserVoice() {
    if (!('speechSynthesis' in window)) return null;
    const voices = window.speechSynthesis.getVoices();
    return voices.find((v) => /^pl(-|_|$)/i.test(v.lang)) || null;
  }

  function createPlayer({ onState, onError } = {}) {
    let audio = null;
    let currentId = null;
    let token = 0;

    function setState(state, id) {
      if (onState) onState(state, id);
    }

    function stop() {
      token += 1;
      if (audio) {
        audio.pause();
        audio.removeAttribute('src');
        audio.load();
        audio = null;
      }
      if ('speechSynthesis' in window && window.speechSynthesis.speaking) window.speechSynthesis.cancel();
      if (currentId !== null) {
        const id = currentId;
        currentId = null;
        setState('idle', id);
      }
    }

    function finish(id, myToken) {
      if (myToken !== token) return;
      audio = null;
      currentId = null;
      setState('idle', id);
    }

    function fail(id, myToken, code) {
      if (myToken !== token) return;
      audio = null;
      currentId = null;
      setState('error', id);
      if (onError) onError(code, id);
    }

    // source: { url } albo { speech: { text, rate } }
    async function play(source, id) {
      stop();
      const myToken = token;
      currentId = id;

      if (source.url) {
        audio = new Audio(source.url);
        audio.addEventListener('ended', () => finish(id, myToken));
        audio.addEventListener('error', () => fail(id, myToken, 'playback'));
        try {
          await audio.play();
          if (myToken === token) setState('playing', id);
        } catch (err) {
          fail(id, myToken, err && err.name === 'NotAllowedError' ? 'blocked' : 'playback');
        }
        return;
      }

      if (!('speechSynthesis' in window) || typeof window.SpeechSynthesisUtterance !== 'function') {
        fail(id, myToken, 'tts_unavailable');
        return;
      }
      const utterance = new SpeechSynthesisUtterance(source.speech.text);
      utterance.lang = 'pl-PL';
      utterance.rate = source.speech.rate || 1;
      const voice = pickBrowserVoice();
      if (voice) utterance.voice = voice;
      utterance.onend = () => finish(id, myToken);
      utterance.onerror = (e) => {
        if (e.error === 'interrupted' || e.error === 'canceled') return;
        fail(id, myToken, e.error === 'not-allowed' ? 'blocked' : 'playback');
      };
      window.speechSynthesis.speak(utterance);
      setState('playing', id);
    }

    return {
      play,
      stop,
      get currentId() { return currentId; },
    };
  }

  window.AppPlayer = { createPlayer };
})();
