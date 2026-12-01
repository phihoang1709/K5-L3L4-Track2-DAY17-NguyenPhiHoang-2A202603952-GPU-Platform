from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
import torchvision
import torchvision.transforms as T
from PIL import Image

from lab.common import DATA

IMAGE_SIZE = 64
BATCH_SIZE = 256
INFER_BATCH = 256
NUM_WORKERS = 2
MEAN, STD = (0.491, 0.482, 0.447), (0.247, 0.243, 0.262)


class ParcelImages(torch.utils.data.Dataset):
    def __init__(self, split: str):
        d = np.load(DATA / "cifar10k.npz")
        self.x, self.y = d[f"x_{split}"], d[f"y_{split}"]
        self.tf = T.Compose([T.ToTensor(), T.Normalize(MEAN, STD)])

    def __len__(self):
        return len(self.y)

    def __getitem__(self, i):
        img = Image.fromarray(self.x[i]).resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
        return self.tf(img), int(self.y[i])


def build_model() -> torch.nn.Module:
    return torchvision.models.resnet18(num_classes=10)


def make_optimizer(model):
    return torch.optim.SGD(model.parameters(), lr=0.05, momentum=0.9, weight_decay=5e-4)


def _loader(split: str, batch: int, shuffle: bool):
    return torch.utils.data.DataLoader(ParcelImages(split), batch_size=batch, shuffle=shuffle,
                                       num_workers=NUM_WORKERS, pin_memory=True,
                                       persistent_workers=NUM_WORKERS > 0)


def train_loader():
    return _loader("train", BATCH_SIZE, True)


def infer_loader():
    return _loader("test", INFER_BATCH, False)


def train_one_epoch(model, opt, loader, device) -> list[float]:
    model.train()
    model.to(memory_format=torch.channels_last)  # NHWC feeds the fp16 tensor cores
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler(device.type, enabled=use_amp)
    losses = []           # keep losses on the GPU; one sync at the very end
    for step, (x, y) in enumerate(loader):
        x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
        x = x.to(memory_format=torch.channels_last)
        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
            loss = F.cross_entropy(model(x), y)
        opt.zero_grad()
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        losses.append(loss.detach())
        if step % 100 == 0:
            print(f"  step {step:4d}  loss {torch.stack(losses[-100:]).mean().item():.3f}")
    return torch.stack(losses).tolist()


def prepare_for_inference(model, device):
    model = model.to(device).eval().to(memory_format=torch.channels_last)
    return torch.compile(model)  # cold start now includes Inductor compilation


@torch.no_grad()
def infer_step(model, x):
    x = x.to(memory_format=torch.channels_last)
    if x.is_cuda:  # T4 tensor cores are fp16; bf16 needs sm_80+
        with torch.autocast("cuda", dtype=torch.float16):
            return model(x)
    return model(x)
