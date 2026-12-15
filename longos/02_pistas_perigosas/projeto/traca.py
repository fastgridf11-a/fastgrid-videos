#!/usr/bin/env python3
"""Extrai o traçado (linha central) de um mapa raster e salva .npy + prévia.
Uso: python3 traca.py entrada.png saida.npy --modo escuro|marrom|vermelho|azul [--fecha 5] [--inicio x,y]
"""
import argparse

import cv2
import numpy as np
from skimage.morphology import skeletonize

ap = argparse.ArgumentParser()
ap.add_argument("ent")
ap.add_argument("sai")
ap.add_argument("--modo", default="escuro")
ap.add_argument("--fecha", type=int, default=5)
ap.add_argument("--inicio", default=None)
ap.add_argument("--salto", type=int, default=12)
ap.add_argument("--suav", type=int, default=7)
ap.add_argument("--contorno", action="store_true")
ap.add_argument("--abre", type=int, default=0)
ap.add_argument("--minarea", type=int, default=1000)
a = ap.parse_args()

src = cv2.imread(a.ent, cv2.IMREAD_UNCHANGED)
ALFA = src[:, :, 3] if src.ndim == 3 and src.shape[2] == 4 else None
if src.ndim == 3 and src.shape[2] == 4:  # PNG transparente → fundo branco
    al = src[:, :, 3:4].astype(np.float32) / 255
    src = (src[:, :, :3] * al + 255 * (1 - al)).astype(np.uint8)
im = src[:, :, ::-1].astype(int)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
if a.modo == "marrom":
    m = ((r - b) > 20) & (r < 235)
elif a.modo == "vermelho":
    m = (r > 150) & (g < 110) & (b < 110)
elif a.modo == "alfa":
    m = (ALFA > 150) & (np.maximum(np.maximum(r, g), b) < 120)
elif a.modo == "cinza":
    m = (r > 120) & (r < 180) & (abs(r - g) < 12) & (abs(g - b) < 12)
elif a.modo == "azul":
    m = (b > 120) & (r < 110) & (b - r > 50)
else:  # escuro: linha preta/cinza escura
    m = (r < 90) & (g < 90) & (b < 90)
if a.abre:
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a.abre, a.abre)))
n0, lab0, st0, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
m = np.isin(lab0, [i for i in range(1, n0) if st0[i, cv2.CC_STAT_AREA] > a.minarea])
m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a.fecha, a.fecha)))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
m = lab == k
if a.contorno:
    cs, hi = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    furos = [c for c, h in zip(cs, hi[0]) if h[3] >= 0]
    c = max(furos, key=cv2.contourArea)[:, 0, :].astype(float)
    k = a.suav
    ker = np.ones(k) / k
    p = np.c_[np.convolve(np.r_[c[-k:, 0], c[:, 0], c[:k, 0]], ker, "same")[k:-k],
              np.convolve(np.r_[c[-k:, 1], c[:, 1], c[:k, 1]], ker, "same")[k:-k]][::2]
    if a.inicio:
        x0, y0 = map(int, a.inicio.split(","))
        p = np.roll(p, -int(np.argmin(np.hypot(p[:, 0] - x0, p[:, 1] - y0))), axis=0)
    np.save(a.sai, p)
    prev = (src * 0.4 + 153).astype(np.uint8)
    cv2.polylines(prev, [p.astype(np.int32)], True, (0, 0, 220), 3)
    cv2.circle(prev, tuple(p[0].astype(int)), 8, (0, 180, 0), -1)
    cv2.imwrite(a.sai + "_prev.png", prev)
    print(a.sai, len(p), "pts (contorno)")
    raise SystemExit
sk = skeletonize(m)
pts = np.argwhere(sk)
if a.inicio:
    x0, y0 = map(int, a.inicio.split(","))
    cur = tuple(pts[np.argmin(np.hypot(pts[:, 1] - x0, pts[:, 0] - y0))])
else:
    cur = tuple(pts[np.argmin(pts[:, 0])])
rest = set(map(tuple, pts))
seq = [cur]
rest.remove(cur)
while rest:
    arr = np.array(list(rest))
    d = np.abs(arr - np.array(cur)).max(1)
    j = np.argmin(d)
    if d[j] > a.salto:
        break
    cur = tuple(arr[j])
    seq.append(cur)
    rest.remove(cur)
seq = np.array(seq)[:, ::-1].astype(float)
k = a.suav
ker = np.ones(k) / k
xs = np.convolve(np.r_[seq[-k:, 0], seq[:, 0], seq[:k, 0]], ker, "same")[k:-k]
ys = np.convolve(np.r_[seq[-k:, 1], seq[:, 1], seq[:k, 1]], ker, "same")[k:-k]
p = np.c_[xs, ys]
np.save(a.sai, p)
h, w = src.shape[:2]
prev = src.copy()
prev = (prev * 0.4 + 153).astype(np.uint8)
cv2.polylines(prev, [p.astype(np.int32)], False, (0, 0, 220), 3)
cv2.circle(prev, tuple(p[0].astype(int)), 8, (0, 180, 0), -1)
cv2.imwrite(a.sai + "_prev.png", prev)
print(a.sai, len(p), "pts; sobra", len(rest), "de", len(pts))
