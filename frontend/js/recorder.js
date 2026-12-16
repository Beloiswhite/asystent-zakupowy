/*
 * Nagrywanie mowy w przeglądarce (zadanie L6-B1).
 *
 * MediaRecorder zapisuje dźwięk z mikrofonu (zwykle webm/opus), a AnalyserNode z Web Audio API
 * mierzy bieżący poziom sygnału do wskaźnika na ekranie. Gotowe nagranie (Blob) trafia do
 * /api/stt, gdzie backend dekoduje je w Pythonie (backend/app/audio.py) i rozpoznaje mowę.
 *
 * Kody błędów zgłaszane przez onError:
 *   'unsupported'       – przeglądarka nie obsługuje nagrywania,
 *   'permission_denied' – użytkownik nie zezwolił na dostęp do mikrofonu,
 *   'no_microphone'     – nie znaleziono mikrofonu,
 *   'microphone_busy'   – mikrofon jest używany przez inny program,
 *   'too_short'         – nagranie krótsze niż minimum,
 *   'too_large'         – nagranie przekracza limit rozmiaru,
 *   'recording_failed'  – inny błąd nagrywania.
 */
(function () {
  'use strict';

  const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/webm', 'audio/mp4'];

  const supported = Boolean(
    window.MediaRecorder && navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function'
  );

  function pickMimeType() {
    if (!supported || typeof MediaRecorder.isTypeSupported !== 'function') return '';
    return MIME_CANDIDATES.find((m) => MediaRecorder.isTypeSupported(m)) || '';
  }

  function errorCode(err) {
    const name = err && err.name;
    if (name === 'NotAllowedError' || name === 'SecurityError' || name === 'PermissionDeniedError') return 'permission_denied';
    if (name === 'NotFoundError' || name === 'OverconstrainedError' || name === 'DevicesNotFoundError') return 'no_microphone';
    if (name === 'NotReadableError' || name === 'TrackStartError' || name === 'AbortError') return 'microphone_busy';
    return 'recording_failed';
  }

  /*
   * createRecorder({ minMs, maxMs, maxBytes, onStart, onLevel, onTick, onStop, onCancel, onError })
   *   onLevel(level)  – poziom sygnału 0…1 (około 20 razy na sekundę),
   *   onTick(ms)      – czas nagrania,
   *   onStop({ blob, durationMs, mimeType }) – gotowe nagranie.
   */
  function createRecorder(opts) {
    const o = Object.assign({ minMs: 500, maxMs: 30000, maxBytes: 5 * 1024 * 1024 }, opts);
    let state = 'idle'; // idle | starting | recording | stopping
    let stream = null;
    let recorder = null;
    let chunks = [];
    let startedAt = 0;
    let cancelled = false;
    let audioCtx = null;
    let raf = 0;
    let timer = 0;

    function cleanup() {
      cancelAnimationFrame(raf);
      clearInterval(timer);
      if (stream) stream.getTracks().forEach((t) => t.stop());
      if (audioCtx) audioCtx.close().catch(() => {});
      stream = null;
      recorder = null;
      audioCtx = null;
      state = 'idle';
    }

    function startMeter() {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx || !o.onLevel) return;
      try {
        audioCtx = new Ctx();
        const source = audioCtx.createMediaStreamSource(stream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 1024;
        source.connect(analyser);
        const buf = new Float32Array(analyser.fftSize);
        let last = 0;
        const loop = (now) => {
          if (now - last > 50) {
            last = now;
            analyser.getFloatTimeDomainData(buf);
            let sum = 0;
            for (let i = 0; i < buf.length; i += 1) sum += buf[i] * buf[i];
            const db = 20 * Math.log10(Math.sqrt(sum / buf.length) || 1e-8);
            o.onLevel(Math.min(1, Math.max(0, (db + 60) / 60)));
          }
          raf = requestAnimationFrame(loop);
        };
        raf = requestAnimationFrame(loop);
      } catch (_) {
        audioCtx = null; // wskaźnik poziomu jest dodatkiem, nagrywanie działa bez niego
      }
    }

    async function start() {
      if (state !== 'idle') return;
      if (!supported) { o.onError && o.onError('unsupported'); return; }
      state = 'starting';
      cancelled = false;
      chunks = [];
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        });
      } catch (err) {
        cleanup();
        if (o.onError) o.onError(errorCode(err));
        return;
      }
      if (state !== 'starting') { cleanup(); return; } // anulowano w trakcie pytania o zgodę

      const mimeType = pickMimeType();
      try {
        recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      } catch (err) {
        cleanup();
        if (o.onError) o.onError('recording_failed');
        return;
      }

      recorder.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
      recorder.onerror = () => { cleanup(); if (o.onError) o.onError('recording_failed'); };
      recorder.onstop = () => {
        const durationMs = Date.now() - startedAt;
        const type = recorder ? recorder.mimeType || mimeType || 'audio/webm' : mimeType || 'audio/webm';
        const blob = new Blob(chunks, { type });
        const wasCancelled = cancelled;
        cleanup();
        if (wasCancelled) { if (o.onCancel) o.onCancel(); return; }
        if (durationMs < o.minMs || !blob.size) { if (o.onError) o.onError('too_short'); return; }
        if (blob.size > o.maxBytes) { if (o.onError) o.onError('too_large'); return; }
        if (o.onStop) o.onStop({ blob, durationMs, mimeType: type });
      };

      recorder.start(250);
      startedAt = Date.now();
      state = 'recording';
      startMeter();
      timer = setInterval(() => {
        const ms = Date.now() - startedAt;
        if (o.onTick) o.onTick(ms);
        if (ms >= o.maxMs) stop();
      }, 100);
      if (o.onStart) o.onStart({ mimeType: recorder.mimeType || mimeType });
    }

    function stop() {
      if (state === 'starting') { cancel(); return; }
      if (state !== 'recording' || !recorder) return;
      state = 'stopping';
      clearInterval(timer);
      try { recorder.stop(); } catch (_) { cleanup(); }
    }

    function cancel() {
      cancelled = true;
      if (state === 'starting') { state = 'idle'; if (o.onCancel) o.onCancel(); return; }
      stop();
    }

    return {
      get state() { return state; },
      get active() { return state === 'starting' || state === 'recording'; },
      start,
      stop,
      cancel,
    };
  }

  window.AppRecorder = { supported, createRecorder, pickMimeType };
})();
