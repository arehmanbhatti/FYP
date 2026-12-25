"""The annotated video keeps the sound, also when the source's audio times step back (Vorbis in WebM)."""
import sys
from pathlib import Path

import av
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CLIP = ROOT / "data" / "sample_videos" / "leopard_india.webm"


@pytest.mark.skipif(not CLIP.exists(), reason="run scripts/download_videos.py")
def test_vorbis_sound_is_kept(tmp_path):
    from video_pipeline import VideoOut
    out = VideoOut(tmp_path / "a.mp4", (160, 90), 10)
    out.add_sound(CLIP)
    for i in range(154):
        out.write(np.zeros((90, 160, 3), np.uint8), i / 10)
    out.close()
    with av.open(str(tmp_path / "a.mp4")) as box:
        sound = next(s for s in box.streams if s.type == "audio")
        assert abs(float(sound.duration * sound.time_base) - 15.43) < 0.1
