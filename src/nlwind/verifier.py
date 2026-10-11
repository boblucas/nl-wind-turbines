"""Turbine verifier: is there a finished wind turbine with its base near this point?

Frozen DINOv2-base features of the 64 m inner crop and the 256 m context, each in four
rotations; per rotation the inner CLS, mean and central-patch tokens plus the context CLS
go into a logistic regression, and the four rotation probabilities are averaged.
Trained on 1,107 human-labelled candidate locations (see docs/METHOD.md).
"""
import hashlib

import numpy as np
from PIL import Image

from .config import CLASSIFIER_SHA256, DINOV2, DINOV2_REVISION, MODEL_DIR, VERIFIER_THRESHOLD

MEAN = np.array([.485, .456, .406], np.float32)
STD = np.array([.229, .224, .225], np.float32)


class Verifier:
    threshold = VERIFIER_THRESHOLD

    def __init__(self, device=None):
        import joblib
        import torch
        from transformers import Dinov2Model
        path = MODEL_DIR / 'classifier.joblib'
        if hashlib.sha256(path.read_bytes()).hexdigest() != CLASSIFIER_SHA256:
            raise ValueError('classifier.joblib does not match the released checksum')
        self.classifier = joblib.load(path)   # trusted local file (pickle)
        self.torch = torch
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = Dinov2Model.from_pretrained(DINOV2, revision=DINOV2_REVISION).to(self.device).eval()

    def features(self, images):
        """(n, 3, 224, 224) -> (n, 3*768) CLS, mean-patch and central 4x4 patch-mean tokens."""
        torch = self.torch
        from contextlib import nullcontext
        precision = torch.autocast('cuda', dtype=torch.bfloat16) if self.device.startswith('cuda') else nullcontext()
        with torch.inference_mode(), precision:
            state = self.model(pixel_values=images.to(self.device)).last_hidden_state.float()
        patch = state[:, 1:].reshape(-1, 16, 16, 768)
        return torch.cat([state[:, 0], patch.mean((1, 2)), patch[:, 6:10, 6:10].mean((1, 2))], 1)

    def score(self, pairs):
        """Probability per (inner, context) image pair."""
        torch = self.torch
        tensors = []
        for inner, context in pairs:
            for image in (inner, context):
                a = (np.asarray(image.resize((224, 224), Image.Resampling.BICUBIC), np.float32) / 255 - MEAN) / STD
                tensors.append(torch.from_numpy(a.transpose(2, 0, 1).copy()))
        x = torch.stack(tensors)
        x = torch.cat([torch.rot90(x, k, (-2, -1)) for k in range(4)])          # rotation-major
        f = self.features(x).cpu().numpy().astype(np.float16).astype(np.float32)
        f = f.reshape(4, len(pairs), 2, -1)                                       # rot, pair, inner/context, feat
        rows = np.concatenate([f[:, :, 0], f[:, :, 1, :768]], -1)                 # inner all + context CLS
        p = self.classifier.predict_proba(rows.reshape(-1, rows.shape[-1]))[:, 1]
        return p.reshape(4, len(pairs)).mean(0)
