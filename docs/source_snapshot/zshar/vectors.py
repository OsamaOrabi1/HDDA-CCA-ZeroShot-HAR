"""Class vectors: one vector per activity (plus one per video clip, for k-NN), from ~10 short clips per activity.

  pemix  (main)      Meta Perception Encoder PE-Core L/14: 16 frames per clip, frame embeddings averaged; each clip vector
                     averaged with the text vector of "a video of a person <activity>." (both unit length); then centred
                     on the mean of the model's TRAINING classes and rescaled to mean norm 40.
  tsn    (baseline)  TEZARNet's semantic space: 400 Kinetics logits of TSN-ResNet50 (25 frames x 10 crops), unchanged.

Feature files (feats/): {ds}_pe_video_feat.pkl + {ds}_pe_text.npz, {ds}_video_feat.pkl (TSN). Pickles hold
{activity: [(emb, emb), ...]} (TSN: (feat2048, logits400)), one tuple per clip.
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import torch

from .config import NORM_TO, VIDEO_FOLDERS

VIDEO_EXT = (".mp4", ".avi", ".mov", ".mkv", ".webm")


# ---------------------------------------------------------------- extraction
def read_frames(path: str) -> list[np.ndarray]:
    import cv2
    cap, frames = cv2.VideoCapture(path), []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    return frames


class PEEncoder:
    """PE-Core L/14 through open_clip (weights from Hugging Face hub: timm/PE-Core-L-14-336, Apache-2.0)."""

    def __init__(self, device):
        import open_clip
        from PIL import Image
        name = "hf-hub:timm/PE-Core-L-14-336"
        self.model, _, self.pre = open_clip.create_model_and_transforms(name)
        self.model = self.model.to(device).eval()
        self.tok = open_clip.get_tokenizer(name)
        self.Image, self.device = Image, device

    @torch.no_grad()
    def video(self, frames, n=16):
        idx = np.linspace(0, len(frames) - 1, n).round().astype(int)
        rgb = [np.ascontiguousarray(frames[i][:, :, ::-1]) for i in idx]          # BGR -> RGB
        x = torch.stack([self.pre(self.Image.fromarray(f)) for f in rgb]).to(self.device)
        e = torch.nn.functional.normalize(self.model.encode_image(x).float(), dim=-1)
        return torch.nn.functional.normalize(e.mean(0), dim=0).cpu().numpy()

    @torch.no_grad()
    def text(self, prompts):
        e = self.model.encode_text(self.tok(prompts).to(self.device)).float()
        return torch.nn.functional.normalize(e, dim=-1).cpu().numpy()


def clip_folders(videos_root: str | Path, ds: str, map_file: str | Path):
    """[(reader label, [clip paths])] for one dataset; map_file maps video folder names to reader labels."""
    mapping = json.loads(Path(map_file).read_text())
    root = Path(videos_root) / VIDEO_FOLDERS[ds]
    out = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        files = sorted(f for f in d.iterdir() if f.suffix.lower() in VIDEO_EXT)
        out.append((mapping[d.name], files))
    return out


def extract_pe(ds: str, videos_root, map_file, feats_dir, device=None, log=print):
    """Writes feats/{ds}_pe_video_feat.pkl and feats/{ds}_pe_text.npz."""
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    enc, feat = PEEncoder(device), {}
    for label, files in clip_folders(videos_root, ds, map_file):
        feat[label] = [(e, e) for e in (enc.video(read_frames(str(f))) for f in files)]
        log(f"  {label:28} {len(files):3d} clips")
    labels = sorted(feat)
    texts = enc.text([f"a video of a person {l.lower()}." for l in labels])
    Path(feats_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(feats_dir) / f"{ds}_pe_video_feat.pkl", "wb") as f:
        pickle.dump(feat, f)
    np.savez(Path(feats_dir) / f"{ds}_pe_text.npz", labels=np.array(labels), emb=texts)


# TSN (baseline): mmaction2 tsn_r50_1x1x3_100e_kinetics400_rgb rebuilt on torchvision ResNet-50 (no mmcv needed).
TSN_URL = ("https://download.openmmlab.com/mmaction/recognition/tsn/tsn_r50_1x1x3_100e_kinetics400_rgb/"
           "tsn_r50_1x1x3_100e_kinetics400_rgb_20200614-e508be42.pth")
MEAN = np.array([123.675, 116.28, 103.53], dtype=np.float32)
STD = np.array([58.395, 57.12, 57.375], dtype=np.float32)


def _tsn_model(ckpt: str):
    import torchvision
    sd = torch.load(ckpt, map_location="cpu", weights_only=False)["state_dict"]
    out = {}
    for k, v in sd.items():
        if k.startswith("cls_head.fc_cls."):
            out["fc." + k.split(".")[-1]] = v
            continue
        k = k.replace("backbone.", "")
        k = k.replace("conv1.conv.", "conv1.").replace("conv1.bn.", "bn1.") if k.startswith("conv1.") else k
        for i in (1, 2, 3):
            k = k.replace(f".conv{i}.conv.", f".conv{i}.").replace(f".conv{i}.bn.", f".bn{i}.")
        k = k.replace("downsample.conv.", "downsample.0.").replace("downsample.bn.", "downsample.1.")
        out[k] = v
    m = torchvision.models.resnet50(num_classes=400)
    m.load_state_dict(out, strict=True)
    return m.eval()


@torch.no_grad()
def _tsn_video(model, path, device):
    import cv2
    frames = read_frames(path)
    avg = len(frames) / 25.0
    idx = (np.arange(25) * avg + avg / 2.0).astype(int)
    imgs = []
    for i in idx:
        f = frames[min(i, len(frames) - 1)][:, :, ::-1]
        h, w = f.shape[:2]
        nh, nw = (256, int(round(w * 256 / h))) if h <= w else (int(round(h * 256 / w)), 256)
        f = cv2.resize(np.ascontiguousarray(f), (nw, nh), interpolation=cv2.INTER_LINEAR)
        offs = [(0, 0), (0, nw - 224), (nh - 224, 0), (nh - 224, nw - 224), ((nh - 224) // 2, (nw - 224) // 2)]
        crops = [f[y:y + 224, x:x + 224] for y, x in offs]
        imgs.extend(crops + [c[:, ::-1] for c in crops])
    x = torch.from_numpy((np.stack(imgs).astype(np.float32) - MEAN) / STD).permute(0, 3, 1, 2).to(device)
    trunk = torch.nn.Sequential(*list(model.children())[:-1])
    f2048 = torch.cat([trunk(x[i:i + 50]).flatten(1) for i in range(0, len(x), 50)]).mean(0)
    return f2048.cpu().numpy(), model.fc(f2048).cpu().numpy()


def extract_tsn(ds: str, videos_root, map_file, feats_dir, ckpt, device=None, log=print):
    """Writes feats/{ds}_video_feat.pkl (TEZARNet baseline vectors)."""
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    model, feat = _tsn_model(ckpt).to(device), {}
    for label, files in clip_folders(videos_root, ds, map_file):
        feat[label] = [_tsn_video(model, str(f), device) for f in files]
        log(f"  {label:28} {len(files):3d} clips")
    Path(feats_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(feats_dir) / f"{ds}_video_feat.pkl", "wb") as f:
        pickle.dump(feat, f)


# ---------------------------------------------------------------- class vectors used in training / evaluation
class ClassVectors:
    """Per-class clip vectors {class id: (m, D)} for one dataset, plus the centring / rescaling rule.
    The transform for a model is computed from that model's TRAINING classes only (no unseen information)."""

    def __init__(self, ds: str, kind: str, feats_dir: str | Path, names: list[str]):
        feats_dir = Path(feats_dir)
        unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
        if kind == "tsn":
            d = pickle.load(open(feats_dir / f"{ds}_video_feat.pkl", "rb"))
            self.vids = {names.index(k): np.stack([np.asarray(x[1], dtype=np.float32) for x in v]) for k, v in d.items()}
            self.center, self.norm_to = False, 0.0
        elif kind == "pemix":
            d = pickle.load(open(feats_dir / f"{ds}_pe_video_feat.pkl", "rb"))
            vids = {names.index(k): np.stack([np.asarray(x[1], dtype=np.float32) for x in v]) for k, v in d.items()}
            t = np.load(feats_dir / f"{ds}_pe_text.npz")
            txt = {names.index(str(l)): unit(e.astype(np.float32)) for l, e in zip(t["labels"], t["emb"])}
            self.vids = {c: (unit(v) + txt[c][None]) / 2 for c, v in vids.items()}
            self.center, self.norm_to = True, NORM_TO
        elif kind == "petext":   # text only (no videos): one PE text vector per class, centred and rescaled like pemix
            t = np.load(feats_dir / f"{ds}_pe_text.npz")
            self.vids = {names.index(str(l)): unit(e.astype(np.float32))[None] for l, e in zip(t["labels"], t["emb"])}
            self.center, self.norm_to = True, NORM_TO
        else:
            raise ValueError(f"unknown class vectors {kind!r} (tsn | pemix | petext)")
        self.dim = next(iter(self.vids.values())).shape[1]

    def transform(self, base):
        B = np.stack([self.vids[c].mean(0) for c in base])
        mu = B.mean(0) if self.center else np.zeros(B.shape[1], dtype=B.dtype)
        scale = self.norm_to / float(np.linalg.norm(B - mu, axis=1).mean()) if self.norm_to else 1.0
        return mu, scale

    def protos(self, classes, base, device="cpu"):
        """(len(classes), D) class-mean vectors, transformed with the statistics of `base` (training classes)."""
        mu, scale = self.transform(base)
        P = (np.stack([self.vids[c].mean(0) for c in classes]) - mu) * scale
        return torch.tensor(P.astype(np.float32), device=device)

    def clips(self, classes, base):
        """Individual clip vectors and their class positions (for k-NN prediction)."""
        mu, scale = self.transform(base)
        X = (np.concatenate([self.vids[c] for c in classes]) - mu) * scale
        y = np.concatenate([[i] * len(self.vids[c]) for i, c in enumerate(classes)])
        return X, y
