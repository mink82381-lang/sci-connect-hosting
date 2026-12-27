"""Local V4.3 motion regressions, independent of GPU/network browser navigation."""
from pathlib import Path
import subprocess
import json
import pytest
cv2=pytest.importorskip('cv2',reason='pip install -r requirements-dev.txt')
BASE=Path(__file__).resolve().parents[1]
VIDEO=BASE/'static/assets/motion/sci-signal-loop.mp4'
POSTER=BASE/'static/assets/motion/sci-signal-poster.jpg'

def test_original_video_valid_and_silent():
    assert VIDEO.exists() and VIDEO.stat().st_size < 3_000_000
    details=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height','-show_entries','format=duration','-of','json',str(VIDEO)]))
    assert len(details['streams'])==1
    assert details['streams'][0]['codec_type']=='video'
    assert details['streams'][0]['width']==960
    assert float(details['format']['duration'])==8.0
    assert POSTER.exists() and POSTER.stat().st_size>10_000

def test_video_has_actual_moving_pulses():
    cap=cv2.VideoCapture(str(VIDEO));assert cap.isOpened()
    cap.set(cv2.CAP_PROP_POS_MSEC,200)
    ok,frm_a=cap.read();assert ok
    cap.set(cv2.CAP_PROP_POS_MSEC,4000)
    ok,frm_b=cap.read();assert ok
    cap.release()
    assert cv2.absdiff(frm_a,frm_b).mean()>.12 # actual moving rendered data, not a still image

def test_route_wiring_and_motion_controls():
    src=(BASE/'static/app.js').read_text()
    idx=(BASE/'static/index.html').read_text()
    media=(BASE/'static/sci-motion.js').read_text()
    assert 'SCI_MOTION?.beforeRender' in src
    assert 'SCI_MOTION?.afterRender(target)' in src
    assert src.count('sci-ambient-toggle')>=2
    assert 'sci-signal-ribbon' in src
    assert 'sci-motion.js' in idx and 'sci-motion.css' in idx
    for feature in ['prefers-reduced-motion','video.muted=true','video.loop=true','visibilitychange','IntersectionObserver','sci-connect-ambient-paused','pagehide']:
        assert feature in media
    assert 'sci-connect-shell-v44' in (BASE/'static/sw.js').read_text()
