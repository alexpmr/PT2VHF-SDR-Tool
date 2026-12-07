"""Arrastar o waterfall desloca só a vista/centro; a sintonia (VFO) se mantém."""
from types import SimpleNamespace

from pt2vhf.engine import Engine
from pt2vhf.ui.main_window import MainWindow, pan_center_keeping_vfo

FS = 2_400_000


class _Source:
    tunable = True

    def __init__(self, center):
        self.center_freq = center
        self.sample_rate = FS

    def check_freq(self, _f):
        return None

    def set_center_freq(self, f):
        self.center_freq = f


class _Engine:
    running = True
    hold_center = False

    def __init__(self, vfo, center):
        self.vfo = vfo
        self.source = _Source(center)
        self.rx = SimpleNamespace(bandwidth=12_000, set_offset=lambda off: None)
        self.sample_rate = FS
        self.centers = []

    def set_center(self, c):
        self.centers.append(c)
        self.source.set_center_freq(c)


def _window(eng):
    tuned = []
    win = SimpleNamespace(engine=eng, tune=lambda *a, **k: tuned.append(a),
                          statusBar=lambda: SimpleNamespace(showMessage=lambda *a: None))
    return win, tuned


def test_pan_moves_center_without_touching_vfo():
    eng = _Engine(vfo=145_500_000, center=145_800_000)
    win, tuned = _window(eng)
    MainWindow._pan_to(win, 145_200_000)
    assert tuned == []
    assert eng.vfo == 145_500_000
    assert eng.centers == [145_200_000]


def test_far_pan_is_clamped_so_vfo_stays_in_band():
    eng = _Engine(vfo=145_500_000, center=145_800_000)
    win, tuned = _window(eng)
    MainWindow._pan_to(win, 150_000_000)
    assert tuned == [] and eng.vfo == 145_500_000
    c = eng.centers[-1]
    assert abs(c - eng.vfo) < FS / 2 * 0.9 - 6_000
    # Engine real não recentraliza no VFO depois desse centro.
    real = Engine.__new__(Engine)
    real.source = eng.source
    real.rx = SimpleNamespace(bandwidth=12_000, set_offset=lambda off: None)
    real.hold_center = False
    real.wf_lines, real.wf_zoom_lines = [], []
    Engine._retune(real, eng.vfo)
    assert eng.source.center_freq == c


def test_helper_clamps_both_sides():
    vfo, bw = 100e6, 10e3
    margin = FS / 2 * 0.85 - bw / 2
    assert pan_center_keeping_vfo(vfo + 0.5e6, vfo, FS, bw) == vfo + 0.5e6
    assert pan_center_keeping_vfo(vfo - 5e6, vfo, FS, bw) == vfo - margin
    assert pan_center_keeping_vfo(vfo + 5e6, vfo, FS, bw) == vfo + margin
