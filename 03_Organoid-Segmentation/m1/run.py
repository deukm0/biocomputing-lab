"""뇌 오가노이드 명시야 사진에서 오가노이드 영역 분할 (Zenodo 10301912, CC BY 4.0).

아래 설정은 결과를 보기 전에 고정했다.
- 분할: 오가노이드 단위 5회차 교차검증, 클론 비율 맞춤 (원논문과 같은 방식, 배정 자체는 다름)
- 점수: 원본 해상도의 이미지별 Dice
- 방법 1 classic : 학습 없음. 밝기 변화(기울기) → 오츠 임계값 → 가운데 덩어리
- 방법 2 sam     : 학습 없음. SAM(ViT-B)에 가운데 점 / 가운데 상자만 알려줌
- 방법 3 segformer: MiT-B0, 256x192, 1000회, 배치 2, AdamW 1e-4, CE + 10*Dice (원논문 설정)
  원논문과 다른 점: 검증 점수로 모델을 고르지 않고 마지막 모델을 쓴다.
- 추가 A: 한 실험실 사진으로만 학습하고 두 실험실에서 시험
- 추가 B: 학습 오가노이드를 2, 4, 8, 16개로 줄이기

이어하기: results/<이름>.csv 가 있으면 건너뛴다.
실행: python -I run.py [--smoke]
"""
import csv
import glob
import os
import random
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from scipy import ndimage as ndi

SMOKE = "--smoke" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(os.environ.get("BIOCOMP_DATA_DIR", os.path.join(REPO, "external", "data")),
                    "zenodo_organoid_images")
ROOT = os.path.join(DATA, "extracted", "data")
OUT = os.path.join(HERE, "results_smoke" if SMOKE else "results")
MODELS = os.path.join(DATA, "models_smoke" if SMOKE else "models")
os.makedirs(OUT, exist_ok=True)
os.makedirs(MODELS, exist_ok=True)
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
W, H = 256, 192
ITERS = 20 if SMOKE else 1000

ROWS = list(csv.DictReader(open(glob.glob(os.path.join(ROOT, "*.csv"))[0])))
PATHS = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(ROOT, "imgs", "*"))}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def image(i):
    return np.array(Image.open(PATHS[i]).convert("RGB"))


def mask(i):
    return np.load(os.path.join(ROOT, "labels", i + ".npy")).astype(bool)


def dice(p, g):
    s = p.sum() + g.sum()
    return 1.0 if s == 0 else 2 * (p & g).sum() / s


def record(r, p):
    g = mask(r["img_id"])
    return dict(img_id=r["img_id"], org_id=r["org_id"], clone=r["Clone"], day=r["Day"],
                lab=r["Imaging"], dice=round(float(dice(p, g)), 5),
                pred_area=int(p.sum()), gt_area=int(g.sum()))


def save(name, recs):
    tmp = os.path.join(OUT, name + ".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0]))
        w.writeheader()
        w.writerows(recs)
    os.replace(tmp, os.path.join(OUT, name + ".csv"))
    d = {lab: np.mean([x["dice"] for x in recs if x["lab"] == lab] or [np.nan]) for lab in ("LabA", "LabB")}
    log(f"저장 {name}: n={len(recs)} Dice LabA={d['LabA']:.3f} LabB={d['LabB']:.3f}")


def done(name):
    return os.path.exists(os.path.join(OUT, name + ".csv"))


def make_folds():
    """오가노이드 → 회차(0~4). 클론별로 섞어 이어 붙인 뒤 돌아가며 배정."""
    rng = random.Random(0)
    order = []
    for c in sorted({r["Clone"] for r in ROWS}):
        ids = sorted({r["org_id"] for r in ROWS if r["Clone"] == c}, key=int)
        rng.shuffle(ids)
        order += ids
    return {o: k % 5 for k, o in enumerate(order)}


FOLD = make_folds()


# ---------- 방법 1: 고전 영상처리 ----------
def classic(img):
    h0, w0 = img.shape[:2]
    small = np.array(Image.fromarray(img).convert("L").resize((512, round(512 * h0 / w0))), float)
    g = ndi.gaussian_gradient_magnitude(small, 2)
    hist, edges = np.histogram(g, 256)
    mids = (edges[:-1] + edges[1:]) / 2
    w1 = np.cumsum(hist)
    w2 = w1[-1] - w1
    s1 = np.cumsum(hist * mids)
    var = w1 * w2 * (s1 / np.maximum(w1, 1) - (s1[-1] - s1) / np.maximum(w2, 1)) ** 2
    m = g > mids[np.argmax(var)]
    m = ndi.binary_closing(m, iterations=4)
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, iterations=4)
    lab, n = ndi.label(m)
    if n == 0:
        return np.zeros((h0, w0), bool)
    h, w = small.shape
    idx = np.arange(1, n + 1)
    area = ndi.sum(m, lab, idx)
    cen = np.array(ndi.center_of_mass(m, lab, idx))
    dist = np.hypot((cen[:, 0] - h / 2) / h, (cen[:, 1] - w / 2) / w)
    best = idx[np.argmax(area * np.exp(-(dist / 0.25) ** 2))]
    return np.array(Image.fromarray(lab == best).resize((w0, h0), Image.NEAREST))


def run_classic():
    if done("classic"):
        return
    rows = ROWS[:6] if SMOKE else ROWS
    save("classic", [record(r, classic(image(r["img_id"]))) for r in rows])


# ---------- 방법 2: SAM ----------
def run_sam():
    if done("sam_point") and done("sam_box"):
        return
    from transformers import SamModel, SamProcessor
    proc = SamProcessor.from_pretrained("facebook/sam-vit-base")
    model = SamModel.from_pretrained("facebook/sam-vit-base").to(DEV).eval()
    rows = ROWS[:6] if SMOKE else ROWS
    out = {"sam_point": [], "sam_box": []}
    for n, r in enumerate(rows):
        img = image(r["img_id"])
        h, w = img.shape[:2]
        prompts = {"sam_point": dict(input_points=[[[[w / 2, h / 2]]]]),
                   "sam_box": dict(input_boxes=[[[0.1 * w, 0.1 * h, 0.9 * w, 0.9 * h]]])}
        emb = None
        for name, pr in prompts.items():
            inp = proc(img, return_tensors="pt", **pr)
            sizes = (inp.pop("original_sizes"), inp.pop("reshaped_input_sizes"))
            pix = inp.pop("pixel_values")
            # MPS는 float64를 못 받는다
            inp = {k: (v.float() if v.is_floating_point() else v).to(DEV) for k, v in inp.items()}
            with torch.no_grad():
                if emb is None:
                    emb = model.get_image_embeddings(pix.to(DEV))
                res = model(image_embeddings=emb, **inp)
            masks = proc.image_processor.post_process_masks(res.pred_masks.cpu(), *sizes)[0]
            best = int(res.iou_scores[0, 0].argmax())
            out[name].append(record(r, masks[0, best].numpy().astype(bool)))
        if n % 100 == 0:
            log(f"sam {n}/{len(rows)}")
    for name, recs in out.items():
        save(name, recs)


# ---------- 방법 3: SegFormer ----------
def load_cache():
    path = os.path.join(DATA, "cache_256x192.npz")
    if not os.path.exists(path):
        log("작은 크기 이미지 캐시 만드는 중")
        x = np.zeros((len(ROWS), H, W, 3), np.uint8)
        y = np.zeros((len(ROWS), H, W), np.uint8)
        for n, r in enumerate(ROWS):
            x[n] = np.array(Image.fromarray(image(r["img_id"])).resize((W, H), Image.BILINEAR))
            y[n] = np.array(Image.fromarray(mask(r["img_id"])).resize((W, H), Image.NEAREST))
        np.savez(path + ".tmp.npz", x=x, y=y, ids=np.array([r["img_id"] for r in ROWS]))
        os.replace(path + ".tmp.npz", path)
    z = np.load(path)
    assert list(z["ids"]) == [r["img_id"] for r in ROWS]
    return z["x"], z["y"]


def normalize(x):
    x = x.float()
    mean = x.mean(dim=(1, 2, 3), keepdim=True)
    std = x.std(dim=(1, 2, 3), keepdim=True)
    return (x - mean) / (std + 1e-6)


def train_eval(name, train_idx, test_idx, X, Y, seed):
    if done(name):
        return
    from transformers import SegformerForSemanticSegmentation
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = SegformerForSemanticSegmentation.from_pretrained("nvidia/mit-b0", num_labels=2).to(DEV).train()
    head = [p for n, p in model.named_parameters() if n.startswith("decode_head")]
    body = [p for n, p in model.named_parameters() if not n.startswith("decode_head")]
    opt = torch.optim.AdamW([{"params": body, "lr": 1e-4}, {"params": head, "lr": 1e-3}],
                            betas=(0.9, 0.999), weight_decay=0.1)
    base = [1e-4, 1e-3]
    t0 = time.time()
    for it in range(ITERS):
        b = rng.choice(train_idx, 2, replace=len(train_idx) < 2)
        x = torch.from_numpy(X[b]).permute(0, 3, 1, 2)
        y = torch.from_numpy(Y[b]).long()
        for k in range(len(b)):
            if rng.random() < 0.5:
                x[k], y[k] = x[k].flip(-1), y[k].flip(-1)
        x = normalize(x)
        x = x + torch.randn_like(x) * float(np.sqrt(rng.uniform(0.01, 0.1)))
        x, y = x.to(DEV), y.to(DEV)
        for g, lr in zip(opt.param_groups, base):  # 선형 예열 100회 뒤 다항 감소
            g["lr"] = lr * min(1.0, (it + 1) / 100) * (1 - it / ITERS)
        logits = F.interpolate(model(pixel_values=x).logits, size=(H, W), mode="bilinear", align_corners=False)
        prob = logits.softmax(1)[:, 1]
        t = y.float()
        dl = 1 - ((2 * (prob * t).sum((1, 2)) + 1) / (prob.sum((1, 2)) + t.sum((1, 2)) + 1)).mean()
        loss = F.cross_entropy(logits, y) + 10 * dl
        opt.zero_grad()
        loss.backward()
        opt.step()
        if it % 250 == 0 or it == ITERS - 1:
            log(f"{name} it={it} loss={loss.item():.3f} ({time.time() - t0:.0f}s)")
    model.eval()
    torch.save({k: v.cpu() for k, v in model.state_dict().items()}, os.path.join(MODELS, name + ".pt"))
    recs = []
    with torch.no_grad():
        for i in test_idx[:6] if SMOKE else test_idx:
            r = ROWS[i]
            x = normalize(torch.from_numpy(X[i:i + 1]).permute(0, 3, 1, 2)).to(DEV)
            logits = model(pixel_values=x).logits.float().cpu()
            size = mask(r["img_id"]).shape
            logits = F.interpolate(logits, size=size, mode="bilinear", align_corners=False)
            recs.append(record(r, (logits[0, 1] > logits[0, 0]).numpy()))
    save(name, recs)


def select(orgs, lab=None):
    return np.array([n for n, r in enumerate(ROWS)
                     if r["org_id"] in orgs and (lab is None or r["Imaging"] == lab)])


def subset(orgs, k, seed):
    """학습 오가노이드 k개를 클론이 고르게 뽑는다. 작은 묶음은 큰 묶음에 포함된다."""
    rng = random.Random(seed)
    groups = []
    for c in sorted({r["Clone"] for r in ROWS}):
        g = sorted({r["org_id"] for r in ROWS if r["Clone"] == c and r["org_id"] in orgs}, key=int)
        rng.shuffle(g)
        groups.append(g)
    rng.shuffle(groups)
    order = [g[i] for i in range(max(map(len, groups))) for g in groups if i < len(g)]
    return set(order[:k])


def run_segformer():
    X, Y = load_cache()
    folds = [0] if SMOKE else range(5)
    all_orgs = set(FOLD)
    split = {k: ({o for o in all_orgs if FOLD[o] != k}, {o for o in all_orgs if FOLD[o] == k}) for k in range(5)}
    jobs = []
    for k in folds:  # 본 실험 먼저
        tr, te = split[k]
        jobs.append((f"segformer_all_fold{k}", tr, None, te, k))
    for k in folds:
        tr, te = split[k]
        for lab in ("LabA", "LabB"):
            jobs.append((f"segformer_only{lab}_fold{k}", tr, lab, te, k))
    for n_org in (2, 4, 8, 16):
        for k in folds:
            tr, te = split[k]
            jobs.append((f"segformer_n{n_org:02d}_fold{k}", subset(tr, n_org, k), None, te, k))
    for j, (name, tr, lab, te, seed) in enumerate(jobs):
        assert not (tr & te)
        log(f"[{j + 1}/{len(jobs)}] {name}")
        train_eval(name, select(tr, lab), select(te), X, Y, seed)
        if DEV == "mps":
            torch.mps.empty_cache()


if __name__ == "__main__":
    log("장치", DEV, "smoke" if SMOKE else "")
    failed = []
    for stage in (run_classic, run_segformer, run_sam):
        try:
            stage()
        except Exception:
            import traceback
            traceback.print_exc()
            failed.append(stage.__name__)
    log("끝. 실패:", failed or "없음")
    sys.exit(1 if failed else 0)
