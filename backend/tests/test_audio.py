import numpy as np
import pytest
import soundfile as sf

from app.audio import (MAX_BYTES, PEAK_TARGET_DBFS, TARGET_RATE, AudioError, decode, normalize_peak, peak_dbfs,
                       prepare_audio, rms_dbfs, to_wav_bytes, trim_silence)
from conftest import silence, tone, wav_bytes, webm_opus_bytes


def assert_audio_error(code, data, **kwargs):
    with pytest.raises(AudioError) as err:
        prepare_audio(data, **kwargs)
    assert err.value.code == code
    assert err.value.detail


# ---------------------------------------------------------------- poprawne nagrania

def test_wav_stereo_44k_becomes_mono_16k():
    result = prepare_audio(wav_bytes(tone(2.0, channels=2)))
    assert result.sample_rate == TARGET_RATE
    assert result.samples.dtype == np.float32
    assert result.samples.ndim == 1
    assert result.duration_s == pytest.approx(2.0, abs=0.05)


def test_webm_opus_from_browser_is_decoded():
    try:
        data = webm_opus_bytes(tone(1.5, rate=48_000))
    except Exception as err:  # FFmpeg bez kodera opus
        pytest.skip(f"brak kodera opus: {err}")
    result = prepare_audio(data)
    assert result.duration_s == pytest.approx(1.5, abs=0.1)


def test_silence_around_speech_is_trimmed_with_padding():
    signal = np.concatenate([silence(1.0), tone(1.0), silence(1.0)])
    result = prepare_audio(wav_bytes(signal))
    assert result.original_duration_s == pytest.approx(3.0, abs=0.02)
    assert result.duration_s == pytest.approx(1.3, abs=0.06)


def test_quiet_recording_is_normalized_to_target_peak():
    result = prepare_audio(wav_bytes(tone(1.0, dbfs=-30)))
    assert peak_dbfs(result.samples) == pytest.approx(PEAK_TARGET_DBFS, abs=0.2)
    assert result.level_dbfs == pytest.approx(-33, abs=1)


def test_recording_is_saved_when_directory_given(tmp_path):
    result = prepare_audio(wav_bytes(tone(1.0)), save_dir=tmp_path / "recordings")
    assert result.saved_path is not None and result.saved_path.exists()
    data, rate = sf.read(result.saved_path)
    assert rate == TARGET_RATE and data.ndim == 1


def test_nothing_is_saved_by_default(tmp_path):
    assert prepare_audio(wav_bytes(tone(1.0))).saved_path is None


# ---------------------------------------------------------------- błędy

def test_empty_file():
    assert_audio_error("audio_invalid", b"")


def test_garbage_bytes():
    assert_audio_error("audio_invalid", b"to nie jest plik audio" * 50)


def test_too_short():
    assert_audio_error("audio_too_short", wav_bytes(tone(0.3)))


def test_too_long():
    assert_audio_error("audio_too_long", wav_bytes(tone(31.0, rate=16_000), rate=16_000))


def test_file_over_size_limit():
    assert_audio_error("audio_too_long", b"\0" * (MAX_BYTES + 1))


def test_digital_silence():
    assert_audio_error("no_speech", wav_bytes(silence(2.0)))


def test_background_noise_only():
    rng = np.random.default_rng(0)
    noise = (rng.standard_normal(44_100 * 2) * 10 ** (-62 / 20)).astype(np.float32)
    assert_audio_error("no_speech", wav_bytes(noise))


def test_custom_limits_are_respected():
    assert_audio_error("audio_too_long", wav_bytes(tone(3.0)), max_duration_s=2.0)


def test_unknown_error_code_is_rejected():
    with pytest.raises(ValueError):
        AudioError("cos_innego", "x")


# ---------------------------------------------------------------- funkcje pomocnicze

def test_decode_resamples_to_16k():
    samples = decode(wav_bytes(tone(1.0, rate=22_050), rate=22_050))
    assert samples.size == pytest.approx(TARGET_RATE, rel=0.01)


def test_trim_returns_empty_for_silence():
    assert trim_silence(np.zeros(TARGET_RATE, dtype=np.float32)).size == 0


def test_normalize_never_clips():
    x = np.array([0.0, 0.5, -0.25], dtype=np.float32)
    y = normalize_peak(x, 0.0)
    assert np.max(np.abs(y)) <= 1.0
    assert normalize_peak(np.zeros(3, dtype=np.float32)).tolist() == [0, 0, 0]


def test_levels():
    assert rms_dbfs(np.zeros(10, dtype=np.float32)) == float("-inf")
    assert rms_dbfs(np.ones(10, dtype=np.float32)) == pytest.approx(0.0)


def test_wav_roundtrip():
    x = tone(0.5, rate=TARGET_RATE)
    data = to_wav_bytes(x)
    assert data[:4] == b"RIFF"
