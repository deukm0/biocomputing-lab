"""Tohoku 음성 과제 데이터(Sumi et al., PNAS 2023, Zenodo 7792577) 로더.

데이터 위치: 환경변수 TOHOKU_DATA_DIR, 없으면 <저장소>/02_ResorvoirComputing/raw_data/Experiments.
파일 하나 = 시행 하나 = 헤더 없는 CSV, 행 = 뉴런(60), 열 = 시간(200프레임, 50 ms, 10초).
축 방향은 논문("뉴런 60개·20 Hz")과 파일 형태에 근거한 해석이다. Zenodo 설명과는 충돌한다(02 BRIEF 한계).
"""
import os
import re
from pathlib import Path

import numpy as np

N_NEURONS = 60
N_FRAMES = 200          # 50 ms × 200 = 10초
FRAME_SEC = 0.05
CONDITIONS = ("f1_zero", "f1_one", "m1_zero", "m1_one")   # 4분류 라벨 순서 = 0, 1, 2, 3
N_REPEATS = 10          # 조건별 파일 1..10
TASK_DIR = "Speech recognition task"


def data_dir() -> Path:
    env = os.environ.get("TOHOKU_DATA_DIR")
    default = Path(__file__).resolve().parents[1] / "02_ResorvoirComputing" / "raw_data" / "Experiments"
    path = Path(env) if env else default
    if not (path / TASK_DIR).is_dir():
        raise FileNotFoundError(f"Tohoku 데이터가 없다: {path / TASK_DIR} (TOHOKU_DATA_DIR 확인)")
    return path / TASK_DIR


def all_networks() -> list[str]:
    """폴더에 있는 모든 네트워크 이름, 번호순."""
    names = [p.name for p in data_dir().iterdir() if re.fullmatch(r"Network\d+", p.name)]
    return sorted(names, key=lambda n: int(n[7:]))


def has_all_conditions(network: str) -> bool:
    folder = data_dir() / network
    return all((folder / f"{c}{i}.csv").is_file() for c in CONDITIONS for i in range(1, N_REPEATS + 1))


def selected_networks() -> list[str]:
    """BRIEF 규칙: 네 조건 × 10파일을 모두 갖춘 네트워크만. (결과 전에 고정한 규칙)"""
    return [n for n in all_networks() if has_all_conditions(n)]


def load_trial(network: str, condition: str, repeat: int) -> np.ndarray:
    """시행 하나. shape (60 뉴런, 200 프레임)"""
    if condition not in CONDITIONS:
        raise ValueError(f"조건은 {CONDITIONS} 중 하나: {condition}")
    if not 1 <= repeat <= N_REPEATS:
        raise ValueError(f"repeat는 1..{N_REPEATS}: {repeat}")
    return np.loadtxt(data_dir() / network / f"{condition}{repeat}.csv", delimiter=",")


def load_network(network: str) -> np.ndarray:
    """네트워크 하나의 40시행. shape (4 조건, 10 반복, 60, 200). 조건 순서 = CONDITIONS"""
    return np.stack([
        np.stack([load_trial(network, c, i) for i in range(1, N_REPEATS + 1)])
        for c in CONDITIONS
    ])


def load_spon(network: str) -> np.ndarray | None:
    """자발 활동. Network11~14에는 없다 → None"""
    path = data_dir() / network / "Spon.csv"
    return np.loadtxt(path, delimiter=",") if path.is_file() else None
