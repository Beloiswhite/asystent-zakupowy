"""Wspólne pomocnicze funkcje testów: generowanie sygnałów i plików audio bez nagrywania."""
import io

import av
import numpy as np
import pytest
import soundfile as sf


def tone(seconds, rate=44_100, freq=220.0, dbfs=-6.0, channels=1):
    t = np.arange(int(seconds * rate)) / rate
    x = (10 ** (dbfs / 20)) * np.sin(2 * np.pi * freq * t)
    x = x.astype(np.float32)
    return np.stack([x] * channels, axis=1) if channels > 1 else x


def silence(seconds, rate=44_100):
    return np.zeros(int(seconds * rate), dtype=np.float32)


def wav_bytes(samples, rate=44_100):
    buf = io.BytesIO()
    sf.write(buf, samples, rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def webm_opus_bytes(samples, rate=48_000):
    """Koduje sygnał tak jak MediaRecorder w Chrome: kontener webm, kodek opus."""
    buf = io.BytesIO()
    with av.open(buf, mode="w", format="webm") as out:
        stream = out.add_stream("libopus", rate=rate, layout="mono")
        frame_size = 960
        pts = 0
        for start in range(0, samples.size, frame_size):
            chunk = samples[start:start + frame_size]
            if chunk.size < frame_size:
                chunk = np.pad(chunk, (0, frame_size - chunk.size))
            frame = av.AudioFrame.from_ndarray(chunk.reshape(1, -1).astype(np.float32), format="flt", layout="mono")
            frame.sample_rate = rate
            frame.pts = pts
            pts += frame_size
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode(None):
            out.mux(packet)
    return buf.getvalue()


@pytest.fixture
def make_tone():
    return tone


@pytest.fixture
def make_silence():
    return silence
