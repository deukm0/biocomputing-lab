"""분할표(m1/splits.csv)대로 리드아웃을 학습·시험하고 라벨 섞기 대조를 돌린다.

실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/run_readout.py four [n_perm] [--methods A,B5] [--suffix _supp]
출력: m2/results/<task>.npz  (네트워크 × 방법 × 분할 방식별 겹마다 맞힌 개수, 섞기 결과, 혼동 행렬)

라벨 섞기: 각 겹의 학습 라벨만 무작위로 섞고 나머지는 같은 절차. 같은 네트워크 안에서는
네 방법이 같은 섞기 순서를 쓴다(짝 비교). 난수는 seed 0에서 네트워크·분할 방식별로 갈라 쓴다.
"""
import os
import sys

# 프로세스마다 행렬 연산 스레드 1개: 10코어에 프로세스 10개 × 다중 스레드가 서로 밀어내는 것을 막는다
for _v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import pickle
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "external" / "data_analysis_code"))
sys.path.insert(0, str(HERE))
from readout import EXPLORE_METHODS, METHODS, SUPP_METHODS, make_readout  # noqa: E402
from tohoku import CONDITIONS, load_network, selected_networks  # noqa: E402

SPLITS = pd.read_csv(HERE.parent / "m1" / "splits.csv")
SEED = 0


def label(task, condition):
    """4분류·같은 화자: 과제 안 조건 순서. 화자 전환: 숫자(zero=0, one=1)."""
    if task.startswith("transfer"):
        return 0 if condition.endswith("zero") else 1
    conds = list(SPLITS[SPLITS.task == task].condition.drop_duplicates())
    return conds.index(condition)


def fold_data(task, net, scheme, n_perm):
    """(네트워크, 분할 방식)의 겹별 자료와 섞기 순서. 섞기는 겹 순서대로 한 난수열에서 뽑는다(이전 실행과 같은 순서)."""
    X = load_network(net)                                   # (4 조건, 10 반복, 60, 200)
    get = lambda c, r: X[CONDITIONS.index(c), r - 1]        # noqa: E731
    schemes = sorted(SPLITS[SPLITS.task == task].scheme.unique())
    df = SPLITS[(SPLITS.task == task) & (SPLITS.scheme == scheme)]
    rng = np.random.default_rng([SEED, int(net[7:]), schemes.index(scheme)])
    data = []
    for k in sorted(df.fold.unique()):
        g = df[df.fold == k]
        tr, te = g[g.role == "train"], g[g.role == "test"]
        Xtr = np.stack([get(c, r) for c, r in zip(tr.condition, tr.repeat)])
        Xte = np.stack([get(c, r) for c, r in zip(te.condition, te.repeat)])
        ytr = np.array([label(task, c) for c in tr.condition])
        yte = np.array([label(task, c) for c in te.condition])
        perms = np.stack([rng.permutation(ytr) for _ in range(n_perm)])
        data.append((Xtr, Xte, ytr, yte, perms))
    return data


def run_job(args):
    """일감 하나 = (네트워크, 분할 방식, 겹). 코어가 끝까지 일하도록 잘게 쪼갠다."""
    task, net, scheme, j, n_perm, methods = args
    data = fold_data(task, net, scheme, n_perm)
    K = int(max(d[2].max() for d in data)) + 1
    Xtr, Xte, ytr, yte, perms = data[j]
    out = {}
    for m in methods:
        ro = make_readout(Xtr, Xte, m)
        pte, ptr = ro.run(ytr, K)
        conf = np.zeros((K, K), int)
        np.add.at(conf, (yte, pte), 1)
        perm = np.array([(ro.run(perms[p], K)[0] == yte).sum() for p in range(n_perm)])
        out[m] = dict(obs=(pte == yte).sum(), n_test=len(yte), train_acc=(ptr == ytr).mean(), perm=perm, conf=conf)
    return (net, scheme, j), out


def main(task, n_perm, methods=METHODS, suffix=""):
    """일감 하나가 끝날 때마다 parts/에 저장하고 진행률을 찍는다. 중간에 끊겨도 다시 실행하면 남은 일감만 계산한다."""
    nets = selected_networks()
    folds = SPLITS[SPLITS.task == task].groupby("scheme").fold.nunique().to_dict()
    jobs = [(task, n, s, j, n_perm, methods) for n in nets for s in folds for j in range(folds[s])]
    parts_dir = HERE / "results" / "parts" / f"{task}{suffix}_p{n_perm}"
    parts_dir.mkdir(parents=True, exist_ok=True)
    part = lambda n, s, j: parts_dir / f"{n}_{s}_{j}.pkl"  # noqa: E731
    todo = [jb for jb in jobs if not part(*jb[1:4]).exists()]
    print(f"일감 {len(jobs)}개 중 {len(jobs) - len(todo)}개는 이미 끝남, {len(todo)}개 계산", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor() as ex:
        futs = [ex.submit(run_job, jb) for jb in todo]
        for i, f in enumerate(as_completed(futs), 1):
            key, out = f.result()
            with open(part(*key), "wb") as fh:
                pickle.dump(out, fh)
            el = time.time() - t0
            left = el / i * (len(todo) - i)
            print(f"[{time.strftime('%H:%M:%S')}] {len(jobs) - len(todo) + i}/{len(jobs)} 완료 · "
                  f"경과 {el / 60:.0f}분 · 남은 시간 약 {left / 60:.0f}분", flush=True)
    res = {}
    for jb in jobs:
        with open(part(*jb[1:4]), "rb") as fh:
            res[jb[1:4]] = pickle.load(fh)
    flat = {}
    for n in nets:
        for s, nf in folds.items():
            for m in methods:
                parts = [res[(n, s, j)][m] for j in range(nf)]
                key = f"{n}|{s}|{m}|"
                flat[key + "obs"] = np.array([p["obs"] for p in parts])
                flat[key + "n_test"] = np.array([p["n_test"] for p in parts])
                flat[key + "train_acc"] = np.mean([p["train_acc"] for p in parts])
                flat[key + "perm"] = np.stack([p["perm"] for p in parts], axis=1)
                flat[key + "conf"] = sum(p["conf"] for p in parts)
    (HERE / "results").mkdir(exist_ok=True)
    np.savez_compressed(HERE / "results" / f"{task}{suffix}.npz", **flat)
    print(f"저장: results/{task}{suffix}.npz  (네트워크 {len(nets)}, 일감 {len(jobs)}, 섞기 {n_perm})")


if __name__ == "__main__":
    # 예: four 1000 --methods R_A,R_B5 --suffix _supp
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d  # noqa: E731
    methods = tuple(opt("--methods", ",".join(METHODS)).split(","))
    assert set(methods) <= set(METHODS + SUPP_METHODS + EXPLORE_METHODS), methods
    main(a[0], int(a[1]) if len(a) > 1 and a[1].isdigit() else 1000, methods, opt("--suffix", ""))
