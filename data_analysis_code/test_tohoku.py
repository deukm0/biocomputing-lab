"""Tohoku 로더 테스트 (02 M1). 실행: ~/.venvs/biocomp/bin/python data_analysis_code/test_tohoku.py
정확도는 계산하지 않는다. 축·파일 수·결측만 본다.
"""
import numpy as np

from tohoku import (CONDITIONS, N_FRAMES, N_NEURONS, N_REPEATS, all_networks,
                    load_network, load_spon, selected_networks)


def test_selection():
    nets = selected_networks()
    assert nets == [f"Network{i}" for i in range(1, 17)], nets
    assert len(all_networks()) == 29


def test_all_trials():
    for net in selected_networks():
        x = load_network(net)
        assert x.shape == (len(CONDITIONS), N_REPEATS, N_NEURONS, N_FRAMES), (net, x.shape)
        assert np.isfinite(x).all(), f"{net}: NaN/inf"
        # 같은 파일이 두 번 들어가지 않았는지: 40시행이 서로 모두 다른가
        flat = x.reshape(-1, N_NEURONS * N_FRAMES)
        assert len(np.unique(flat, axis=0)) == len(flat), f"{net}: 똑같은 시행 중복"


def test_spon():
    missing = [n for n in selected_networks() if load_spon(n) is None]
    assert missing == ["Network11", "Network12", "Network13", "Network14"], missing


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
