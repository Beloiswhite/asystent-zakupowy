"""Przygotowanie nagrań do rozpoznawania mowy (zadanie L6-B2).

Moduł przyjmuje surowe bajty pliku przesłanego przez przeglądarkę (zwykle webm/opus,
także ogg, wav, mp3) i zwraca sygnał gotowy dla modelu STT: 16 kHz, mono, float32
w zakresie [-1, 1], bez ciszy na brzegach i z wyrównaną głośnością.

Użycie w endpoincie /api/stt (stt.py, osoba A):

    from app.audio import AudioError, prepare_audio

    try:
        prepared = prepare_audio(data, save_dir=settings.recordings_dir)
    except AudioError as err:
        return JSONResponse(status_code=422, content={"error": err.code, "detail": err.detail})
    segments, info = model.transcribe(prepared.samples, language="pl", ...)

faster-whisper przyjmuje tablicę numpy o częstotliwości 16 kHz bezpośrednio, więc nie trzeba
zapisywać pliku tymczasowego.
"""
from __future__ import annotations

import datetime as _dt
import io
import uuid
from dataclasses import dataclass
from pathlib import Path

import av
import numpy as np
import soundfile as sf

TARGET_RATE = 16_000
MAX_BYTES = 5 * 1024 * 1024
MIN_DURATION_S = 0.5
MAX_DURATION_S = 30.0

# Nagranie, którego średni poziom jest niższy, traktujemy jako ciszę (brak mowy).
SILENCE_DBFS = -50.0
# Próg dla ramek przy przycinaniu ciszy na początku i końcu nagrania.
TRIM_DBFS = -42.0
TRIM_FRAME_MS = 20
TRIM_PADDING_S = 0.15
# Po przycięciu musi zostać przynajmniej tyle sygnału, żeby było co rozpoznawać.
MIN_SPEECH_S = 0.25
PEAK_TARGET_DBFS = -1.0

ERROR_CODES = ("audio_invalid", "audio_too_short", "audio_too_long", "no_speech")


class AudioError(ValueError):
    """Błąd nagrania. `code` odpowiada kodom błędów z kontraktu API (HTTP 422)."""

    def __init__(self, code: str, detail: str):
        if code not in ERROR_CODES:
            raise ValueError(f"Nieznany kod błędu audio: {code}")
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class PreparedAudio:
    samples: np.ndarray          # float32, mono, TARGET_RATE, wartości w [-1, 1]
    sample_rate: int
    duration_s: float            # po przycięciu ciszy
    original_duration_s: float   # przed przycięciem
    level_dbfs: float            # średni poziom (RMS) przed normalizacją
    saved_path: Path | None = None


# ---------------------------------------------------------------- pomiary


def rms_dbfs(samples: np.ndarray) -> float:
    if samples.size == 0:
        return float("-inf")
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
    return 20 * np.log10(rms) if rms > 0 else float("-inf")


def peak_dbfs(samples: np.ndarray) -> float:
    if samples.size == 0:
        return float("-inf")
    peak = float(np.max(np.abs(samples)))
    return 20 * np.log10(peak) if peak > 0 else float("-inf")


# ---------------------------------------------------------------- dekodowanie


def decode(data: bytes, *, max_duration_s: float = MAX_DURATION_S) -> np.ndarray:
    """Dekoduje dowolny format obsługiwany przez FFmpeg do 16 kHz mono float32.

    Dekodowanie kończy się, gdy sygnał przekroczy `max_duration_s` o sekundę: wiadomo już wtedy,
    że nagranie jest za długie, a nie ma sensu trzymać w pamięci kilku minut dźwięku.
    """
    if not data:
        raise AudioError("audio_invalid", "Plik jest pusty.")

    limit = int((max_duration_s + 1) * TARGET_RATE)
    chunks: list[np.ndarray] = []
    collected = 0
    try:
        with av.open(io.BytesIO(data), mode="r") as container:
            streams = [s for s in container.streams if s.type == "audio"]
            if not streams:
                raise AudioError("audio_invalid", "Plik nie zawiera ścieżki dźwiękowej.")
            resampler = av.AudioResampler(format="flt", layout="mono", rate=TARGET_RATE)
            for frame in container.decode(streams[0]):
                for out in resampler.resample(frame):
                    chunk = out.to_ndarray().reshape(-1)
                    chunks.append(chunk)
                    collected += chunk.size
                if collected > limit:
                    break
            else:
                for out in resampler.resample(None):
                    chunks.append(out.to_ndarray().reshape(-1))
    except AudioError:
        raise
    except (av.FFmpegError, ValueError, IndexError, OSError) as err:
        raise AudioError("audio_invalid", f"Nie udało się odczytać nagrania ({type(err).__name__}).") from err

    if not chunks:
        raise AudioError("audio_invalid", "Nagranie nie zawiera próbek dźwięku.")
    samples = np.concatenate(chunks).astype(np.float32, copy=False)
    return np.clip(samples, -1.0, 1.0)


# ---------------------------------------------------------------- obróbka


def trim_silence(samples: np.ndarray, rate: int = TARGET_RATE, *, threshold_dbfs: float = TRIM_DBFS,
                 frame_ms: int = TRIM_FRAME_MS, padding_s: float = TRIM_PADDING_S) -> np.ndarray:
    """Usuwa ciszę z początku i końca, zostawiając niewielki margines przed i po mowie."""
    frame = max(1, int(rate * frame_ms / 1000))
    count = samples.size // frame
    if count == 0:
        return samples
    frames = samples[: count * frame].reshape(count, frame).astype(np.float64)
    rms = np.sqrt(np.mean(np.square(frames), axis=1))
    with np.errstate(divide="ignore"):
        level = 20 * np.log10(rms)
    loud = np.flatnonzero(level > threshold_dbfs)
    if loud.size == 0:
        return samples[:0]
    pad = int(padding_s * rate)
    start = max(0, loud[0] * frame - pad)
    end = min(samples.size, (loud[-1] + 1) * frame + pad)
    return samples[start:end]


def normalize_peak(samples: np.ndarray, target_dbfs: float = PEAK_TARGET_DBFS) -> np.ndarray:
    """Skaluje sygnał tak, żeby najgłośniejsza próbka miała `target_dbfs`."""
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if peak == 0:
        return samples
    gain = (10 ** (target_dbfs / 20)) / peak
    return np.clip(samples * gain, -1.0, 1.0).astype(np.float32)


def to_wav_bytes(samples: np.ndarray, rate: int = TARGET_RATE) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, samples, rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def save_wav(samples: np.ndarray, directory: Path, rate: int = TARGET_RATE) -> Path:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = directory / f"{stamp}-{uuid.uuid4().hex[:8]}.wav"
    sf.write(path, samples, rate, subtype="PCM_16")
    return path


# ---------------------------------------------------------------- całość


def prepare_audio(data: bytes, *, save_dir: Path | str | None = None,
                  max_bytes: int = MAX_BYTES, min_duration_s: float = MIN_DURATION_S,
                  max_duration_s: float = MAX_DURATION_S) -> PreparedAudio:
    """Waliduje i przygotowuje nagranie dla modelu STT.

    Zgłasza AudioError z kodem:
      audio_invalid    – plik pusty, uszkodzony albo bez dźwięku,
      audio_too_long   – plik większy niż `max_bytes` albo dłuższy niż `max_duration_s`,
      audio_too_short  – nagranie krótsze niż `min_duration_s`,
      no_speech        – w nagraniu jest tylko cisza lub szum tła.
    """
    if data and len(data) > max_bytes:
        raise AudioError("audio_too_long", f"Plik ma {len(data) / 1048576:.1f} MB, limit to {max_bytes / 1048576:.0f} MB.")

    samples = decode(data, max_duration_s=max_duration_s)
    duration = samples.size / TARGET_RATE
    if duration > max_duration_s:
        raise AudioError("audio_too_long", f"Nagranie jest dłuższe niż {max_duration_s:.0f} s.")
    if duration < min_duration_s:
        raise AudioError("audio_too_short", f"Nagranie trwa {duration:.1f} s, minimum to {min_duration_s} s.")

    level = rms_dbfs(samples)
    if level < SILENCE_DBFS:
        raise AudioError("no_speech", "W nagraniu słychać tylko ciszę.")

    trimmed = trim_silence(samples)
    if trimmed.size < MIN_SPEECH_S * TARGET_RATE:
        raise AudioError("no_speech", "W nagraniu nie wykryto mowy.")

    normalized = normalize_peak(trimmed)
    saved = save_wav(normalized, Path(save_dir)) if save_dir else None
    return PreparedAudio(
        samples=normalized,
        sample_rate=TARGET_RATE,
        duration_s=round(normalized.size / TARGET_RATE, 3),
        original_duration_s=round(duration, 3),
        level_dbfs=round(level, 1),
        saved_path=saved,
    )
