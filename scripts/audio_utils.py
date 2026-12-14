"""
Week 2 - audio helpers shared by the audio branch scripts.

  load_audio(path)   any audio or video file (wav, mp3, m4a, ogg, webm, mp4, ...) ->
                     16 kHz mono float32 in [-1, 1], the input YAMNet expects.
                     Uses PyAV (FFmpeg bindings), so no separate ffmpeg install is needed.
  load_yamnet()      the pretrained YAMNet model (Google, AudioSet, 521 classes) and its
                     class names. Cached in weights/tfhub/ so it downloads only once.

YAMNet splits audio into 0.96 s frames with a 0.48 s hop and returns, per frame,
521 class scores and a 1024-d embedding.
"""

import csv
import os
from pathlib import Path

import av
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 16000                 # YAMNet sample rate
FRAME_HOP_S = 0.48         # YAMNet frame hop
FRAME_LEN_S = 0.96         # YAMNet frame (patch) length
YAMNET_URL = "https://tfhub.dev/google/yamnet/1"
os.environ.setdefault("TFHUB_CACHE_DIR", str(ROOT / "weights" / "tfhub"))
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")


def load_audio(path, sr=SR):
    """Decode the first audio stream of `path` to mono float32 at `sr` Hz.
    Returns an empty array if the file has no audio stream."""
    with av.open(str(path)) as container:
        streams = [s for s in container.streams if s.type == "audio"]
        if not streams:
            return np.zeros(0, np.float32)
        resampler = av.AudioResampler(format="flt", layout="mono", rate=sr)
        chunks = []
        for frame in container.decode(streams[0]):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in resampler.resample(None):  # flush
            chunks.append(out.to_ndarray().reshape(-1))
    if not chunks:
        return np.zeros(0, np.float32)
    return np.clip(np.concatenate(chunks).astype(np.float32), -1.0, 1.0)


def has_audio(path):
    with av.open(str(path)) as container:
        return any(s.type == "audio" for s in container.streams)


_yamnet = None


def load_yamnet():
    """Return (model, class_names). model(waveform) -> (scores [N, 521], embeddings [N, 1024], spectrogram)."""
    global _yamnet
    if _yamnet is None:
        import tensorflow_hub as hub
        model = hub.load(YAMNET_URL)
        with open(model.class_map_path().numpy().decode(), newline="", encoding="utf-8") as f:
            names = [row["display_name"] for row in csv.DictReader(f)]
        _yamnet = (model, names)
    return _yamnet


def yamnet_frames(waveform):
    """Run YAMNet. Returns (scores [N, 521], embeddings [N, 1024], frame start times [N] in s)."""
    model, _ = load_yamnet()
    if len(waveform) < SR * FRAME_LEN_S:  # YAMNet pads short input, but keep at least one full frame
        waveform = np.pad(waveform, (0, int(SR * FRAME_LEN_S) - len(waveform)))
    scores, emb, _ = model(waveform)
    scores, emb = scores.numpy(), emb.numpy()
    return scores, emb, np.arange(len(scores)) * FRAME_HOP_S
