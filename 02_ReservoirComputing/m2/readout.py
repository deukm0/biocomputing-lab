"""M2·M3 공통 리드아웃. 설정은 PREDICTION 방법 표 그대로이며 결과를 보기 전에 고정했다.

특징 (X: (n, 60 뉴런, 200 프레임))
  A    : 뉴런별 0–10초 평균 → 60
  B5   : 0–5초, 5–10초 평균 → 120
  B2.5 : 0–2.5초, 2.5–10초 평균 → 120
  → 학습 파일로만 맞춘 표준화 + L2 로지스틱 회귀(C = 1.0)

방법 C (논문식): 모든 프레임에 같은 W를 쓰는 릿지 회귀(λ = 1).
  목표 y(t) = 정답 칸 1 (t < 2.5초), 그 밖 0. 시험: 0–2.5초 출력 합의 argmax.
  논문에 없는 세부(결과 전에 정함): 원 ΔF/F 그대로(표준화 안 함), 절편은 넣되 규제 안 함.
  계산 요령: 목표가 0–2.5초에만 있으므로 X'Y = S'·onehot, S = 파일별 0–2.5초 합.
  즉 W = (X'X + λI)⁻¹ S'Y 이고, 라벨을 섞어도 (X'X + λI)⁻¹은 다시 계산할 필요가 없다.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

N_EARLY = 50            # 2.5초 = 50프레임
METHODS = ("A", "B5", "B2.5", "C")
# 보조 분석(결과 전 추가, WORKLOG 2026-12-03): 손실 × 특징 요소별 대조. 모두 표준화 입력.
SUPP_METHODS = ("R_A", "R_B5", "R_B2.5", "R_frame", "L_frame")
# 탐색 분석(결과를 본 뒤 추가, WORKLOG 2026-12-04): 판정 기준 밖, 따로 표시해 보고만 한다.
#   E2.5: 0–2.5초 평균만(60) + 로지스틱. B2.5와 비교하면 2.5–10초 특징의 효과, L_frame과 비교하면 학습 표본 수의 효과.
#   L2.5: 2.5–10초 평균만(60) + 로지스틱. E2.5와 비교하면 뒤 구간에 신호가 있는지. [내 아이디어]
EXPLORE_METHODS = ("E2.5", "L2.5")
LAMBDA = 1.0


def features(X: np.ndarray, method: str) -> np.ndarray:
    if method == "A":
        return X.mean(axis=2)
    if method in ("B5", "B2.5"):
        cut = 100 if method == "B5" else N_EARLY
        return np.concatenate([X[:, :, :cut].mean(axis=2), X[:, :, cut:].mean(axis=2)], axis=1)
    if method == "E2.5":
        return X[:, :, :N_EARLY].mean(axis=2)
    if method == "L2.5":
        return X[:, :, N_EARLY:].mean(axis=2)
    raise ValueError(method)


class LogisticReadout:
    """특징 방법 A·B5·B2.5. fit → predict"""

    def __init__(self, Xtr, Xte, method):
        scaler = StandardScaler().fit(features(Xtr, method))
        self.Ftr = scaler.transform(features(Xtr, method))
        self.Fte = scaler.transform(features(Xte, method))

    def run(self, ytr, n_classes):
        clf = LogisticRegression(C=1.0, max_iter=5000).fit(self.Ftr, ytr)
        return clf.predict(self.Fte), clf.predict(self.Ftr)


def _ridge_inv(F):
    reg = LAMBDA * np.eye(F.shape[1])
    reg[-1, -1] = 0.0                                      # 절편은 규제하지 않음
    return np.linalg.inv(F.T @ F + reg)


def _aug(F):
    return np.concatenate([F, np.ones(F.shape[:-1] + (1,))], axis=-1)


class RidgeFeatureReadout:
    """보조 R_A·R_B5·R_B2.5: 로지스틱과 같은 표준화 특징, 손실만 원-핫 릿지."""

    def __init__(self, Xtr, Xte, method):
        scaler = StandardScaler().fit(features(Xtr, method))
        self.Ftr = _aug(scaler.transform(features(Xtr, method)))
        self.Fte = _aug(scaler.transform(features(Xte, method)))
        self.inv = _ridge_inv(self.Ftr)

    def run(self, ytr, n_classes):
        W = self.inv @ (self.Ftr.T @ np.eye(n_classes)[ytr])
        return (self.Fte @ W).argmax(axis=1), (self.Ftr @ W).argmax(axis=1)


class FrameLogisticReadout:
    """보조 L_frame: 프레임 하나 = 표본 하나. 0–2.5초 프레임은 자극 클래스, 이후는 '배경'(K번).
    판정: 0–2.5초 동안 자극 클래스 점수(decision_function) 합의 argmax."""

    def __init__(self, Xtr, Xte):
        self.n_tr, T = Xtr.shape[0], Xtr.shape[2]
        frames = lambda X: np.transpose(X, (0, 2, 1)).reshape(-1, X.shape[1])  # noqa: E731
        scaler = StandardScaler().fit(frames(Xtr))
        self.Ftr = scaler.transform(frames(Xtr))
        self.Ete = scaler.transform(frames(Xte[:, :, :N_EARLY])).reshape(len(Xte), N_EARLY, -1)
        self.Etr = self.Ftr.reshape(self.n_tr, T, -1)[:, :N_EARLY]
        self.early = np.tile(np.arange(T) < N_EARLY, self.n_tr)

    def run(self, ytr, n_classes):
        yf = np.where(self.early, np.repeat(ytr, len(self.early) // self.n_tr), n_classes)
        clf = LogisticRegression(C=1.0, max_iter=5000).fit(self.Ftr, yf)
        score = lambda E: clf.decision_function(E.reshape(-1, E.shape[2])).reshape(E.shape[0], E.shape[1], -1)  # noqa: E731
        pick = lambda E: score(E).sum(axis=1)[:, :n_classes].argmax(axis=1)  # noqa: E731
        return pick(self.Ete), pick(self.Etr)


class RidgeReadout:
    """방법 C(원 ΔF/F)와 보조 R_frame(표준화). 라벨과 무관한 역행렬을 한 번만 계산해 섞기를 빠르게 한다."""

    def __init__(self, Xtr, Xte, standardize=False):
        Ttr, Tte = np.transpose(Xtr, (0, 2, 1)), np.transpose(Xte, (0, 2, 1))
        if standardize:
            scaler = StandardScaler().fit(Ttr.reshape(-1, Ttr.shape[2]))
            Ttr = scaler.transform(Ttr.reshape(-1, Ttr.shape[2])).reshape(Ttr.shape)
            Tte = scaler.transform(Tte.reshape(-1, Tte.shape[2])).reshape(Tte.shape)
        Ztr, Zte = _aug(Ttr), _aug(Tte)
        self.inv = _ridge_inv(Ztr.reshape(-1, Ztr.shape[2]))
        self.Str = Ztr[:, :N_EARLY].sum(axis=1)            # (n, 61) 0–2.5초 합
        self.Ste = Zte[:, :N_EARLY].sum(axis=1)

    def run(self, ytr, n_classes):
        W = self.inv @ (self.Str.T @ np.eye(n_classes)[ytr])   # (61, K)
        return (self.Ste @ W).argmax(axis=1), (self.Str @ W).argmax(axis=1)


def make_readout(Xtr, Xte, method):
    if method == "C":
        return RidgeReadout(Xtr, Xte)
    if method == "R_frame":
        return RidgeReadout(Xtr, Xte, standardize=True)
    if method == "L_frame":
        return FrameLogisticReadout(Xtr, Xte)
    if method.startswith("R_"):
        return RidgeFeatureReadout(Xtr, Xte, method[2:])
    return LogisticReadout(Xtr, Xte, method)
