"""
Staged demo clip: human_hiking.webm with a chainsaw recording (ESC-50) mixed into its sound.

No test clip has a person and a threat sound together, so this shows the CRITICAL alert working.
It is a demonstration, not a test result: the file name says "staged".

Usage:
    python scripts/make_staged_demo.py      -> data/results/demo_week2/staged_hiking_chainsaw.mp4
"""

import sys
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_audio  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "data"
OUT = ROOT / "results" / "demo_week2" / "staged_hiking_chainsaw.mp4"
SR, START = 44100, 8.0       # the chainsaw starts 8 s into the clip


def main():
    video = ROOT / "sample_videos" / "human_hiking.webm"
    saw = load_audio(ROOT / "audio" / "esc50" / "chainsaw" / "1-116765-A-41.wav", SR)
    sound = load_audio(video, SR) * 0.5
    a = int(START * SR)
    n = min(len(saw), len(sound) - a)
    sound[a:a + n] += 0.8 * saw[:n]
    sound = np.clip(sound, -1, 1).astype(np.float32)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(video)) as src, av.open(str(OUT), "w") as dst:
        vin = src.streams.video[0]
        vout = dst.add_stream("libx264", rate=vin.average_rate)
        cc, size = vout.codec_context, vin.codec_context
        cc.width, cc.height, cc.pix_fmt = size.width, size.height, "yuv420p"
        cc.options, cc.time_base = {"crf": "20", "preset": "veryfast"}, vin.time_base
        aout = dst.add_stream("aac", rate=SR)
        aout.codec_context.layout = "mono"
        for f in src.decode(vin):
            g = f.reformat(format="yuv420p")
            g.pts, g.time_base, g.pict_type = f.pts, f.time_base, 0
            dst.mux(vout.encode(g))
        dst.mux(vout.encode())
        for i in range(0, len(sound), 1024):
            f = av.AudioFrame.from_ndarray(sound[None, i:i + 1024], format="fltp", layout="mono")
            f.sample_rate, f.pts, f.time_base = SR, i, Fraction(1, SR)
            dst.mux(aout.encode(f))
        dst.mux(aout.encode())
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
