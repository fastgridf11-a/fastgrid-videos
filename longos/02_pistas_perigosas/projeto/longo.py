#!/usr/bin/env python3
"""Motor do vídeo longo FastGrid (1920x1080): monta um capítulo a partir de um JSON de 'beats'.

Cada beat tem um trecho 'txt' da narração (a soma dos trechos = narração do capítulo);
o tempo de cada beat vem da proporção de caracteres ajustada às pausas do áudio.
Uso: python3 longo.py cap1.json saida.mp4 [--previas pasta]
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, "/home/claude/teste")
from gerar_diario import fonte, render_titulo, render_tag, tempos_auto, duracao, VERMELHO, BRANCO  # noqa: E402

W, H, FPS = 1920, 1080, 30
BASE = os.path.dirname(os.path.abspath(__file__))
R8 = np.array(VERMELHO, np.uint8)
FG = Image.open("/home/claude/teste/fg.png").convert("RGBA").resize((84, 84), Image.LANCZOS)
TR = 0.5  # duração da transição (s)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return 3 * x * x - 2 * x * x * x


# ------------------------------------------------------------------ camadas RGBA
class Camada:
    """RGBA pré-recortada na caixa útil, para blend rápido."""

    def __init__(self, im):
        a = np.array(im)
        ys, xs = np.nonzero(a[:, :, 3])
        if len(ys) == 0:
            self.vazia = True
            return
        self.vazia = False
        self.y0, self.y1, self.x0, self.x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        c = a[self.y0:self.y1, self.x0:self.x1]
        self.rgb = c[:, :, :3].astype(np.float32)
        self.al = c[:, :, 3:4].astype(np.float32) / 255

    def sobre(self, f, a=1.0, dx=0, dy=0):
        if self.vazia or a <= 0.003:
            return
        y0, y1, x0, x1 = self.y0 + dy, self.y1 + dy, self.x0 + dx, self.x1 + dx
        cy0, cy1, cx0, cx1 = max(y0, 0), min(y1, H), max(x0, 0), min(x1, W)
        if cy0 >= cy1 or cx0 >= cx1:
            return
        rgb = self.rgb[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
        al = self.al[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] * a
        roi = f[cy0:cy1, cx0:cx1]
        roi[:] = (roi * (1 - al) + rgb * al).astype(np.uint8)


def nova():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def titulo(txt, maior=120, menor=70, y=None, tag=None, sub=None, max_l=2, x=None, larg=1600):
    im, d = nova()
    linhas, passo = render_titulo(txt, maior=maior, menor=menor, max_l=max_l, larg=larg)
    yy = y if y is not None else (H - passo * len(linhas)) // 2
    if tag:
        tg = render_tag(tag)
        im.alpha_composite(tg, ((W - tg.width) // 2 if x is None else x, yy - 90))
    for l in linhas:
        im.alpha_composite(l, ((W - l.width) // 2 if x is None else x, yy))
        yy += passo
    if sub:
        fs = fonte("semi", 46)
        sx = (W - d.textlength(sub, font=fs)) // 2 if x is None else x
        d.text((sx, yy + 20), sub, font=fs, fill=(220, 220, 225, 255))
    return Camada(im)


def chip(txt):
    """Faixa inferior esquerda (lower third)."""
    im, d = nova()
    fs = fonte("bold", 44)
    w = int(d.textlength(txt, font=fs))
    d.rectangle([90, 880, 90 + 14, 950], fill=VERMELHO + (255,))
    d.rectangle([104, 880, 104 + w + 50, 950], fill=(12, 12, 16, 215))
    d.text((129, 889), txt, font=fs, fill=BRANCO + (255,))
    return Camada(im)


def credito(txt):
    im, d = nova()
    if txt:
        fs = fonte("semi", 22)
        tw = d.textlength(txt, font=fs)
        d.text((W - 40 - tw, H - 46), txt, font=fs, fill=(215, 215, 220, 210), stroke_width=2, stroke_fill=(0, 0, 0, 160))
    return Camada(im)


MARCA = None


def marca(f):
    global MARCA
    if MARCA is None:
        im, _ = nova()
        im.alpha_composite(FG, (50, 40))
        MARCA = Camada(im)
    MARCA.sobre(f, 0.92)


# ------------------------------------------------------------------ fundos
_GLOW = None
_LISTRA = None


def fundo_animado(t):
    global _GLOW, _LISTRA
    if _GLOW is None:
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
        g = np.exp(-(((xx - W) / 900) ** 2 + (yy / 700) ** 2))
        g = cv2.resize(g, (W, H))[:, :, None]
        _GLOW = np.clip(np.full((H, W, 3), (14, 14, 18), np.float32) + g * np.array(VERMELHO, np.float32) * 0.35, 0, 255).astype(np.uint8)
        big = np.zeros((H, W + 320), np.uint8)
        for x in range(-H - 160, W + 480, 160):
            p = np.array([[x, 0], [x + 60, 0], [x + 60 - H, H], [x - H, H]], np.int32)
            cv2.fillPoly(big, [p], 10)
        _LISTRA = big
    off = int(t * 120) % 160
    f = _GLOW.copy()
    cv2.add(f, cv2.cvtColor(_LISTRA[:, 160 - off:160 - off + W], cv2.COLOR_GRAY2RGB), dst=f)
    return f


_FOTOS = {}


def foto(nome):
    if nome not in _FOTOS:
        p = nome if os.path.isabs(nome) else os.path.join(BASE, "fotos", nome)
        if not os.path.exists(p):
            p = os.path.join("/home/claude/teste/fotos", nome)
        im = cv2.imread(p)
        h, w = im.shape[:2]
        k = 2400 / max(w, h)
        if k < 1:
            im = cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
        _FOTOS[nome] = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    return _FOTOS[nome]


def cover(src, s=1.0, fx=0.5, fy=0.5):
    h, w = src.shape[:2]
    k = max(W / w, H / h) * s
    cw, ch = W / k, H / k
    x0 = min(max(fx * w - cw / 2, 0), w - cw)
    y0 = min(max(fy * h - ch / 2, 0), h - ch)
    M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_GRAD = {}


def escurecer(f, forca, topo=False):
    key = (round(forca, 2), topo)
    if key not in _GRAD:
        g = np.linspace(0, 1, H, dtype=np.float32) ** 2
        if topo:
            g = np.maximum(g, (1 - np.linspace(0, 1, H, dtype=np.float32)) ** 3)
        lut = (1 - g * forca)[:, None, None]
        _GRAD[key] = lut
    f[:] = (f * _GRAD[key]).astype(np.uint8)


def foto_contida(src, t, dur, z0=1.0, z1=1.06):
    """Foto inteira (sem cortar) sobre fundo borrado — para imagens estreitas/antigas."""
    h, w = src.shape[:2]
    bg = cv2.resize(src, (W // 8, H // 8))
    bg = cv2.GaussianBlur(cv2.resize(bg, (W, H)), (0, 0), 25)
    bg = (bg * 0.45).astype(np.uint8)
    z = z0 + (z1 - z0) * (t / max(dur, 0.1))
    k = min((W - 240) / w, (H - 200) / h) * z
    nw, nh = int(w * k), int(h * k)
    im = cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA)
    x0, y0 = (W - nw) // 2, (H - nh) // 2
    cx0, cy0 = max(x0, 0), max(y0, 0)
    cx1, cy1 = min(x0 + nw, W), min(y0 + nh, H)
    bg[cy0:cy1, cx0:cx1] = im[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    cv2.rectangle(bg, (cx0 - 3, cy0 - 3), (cx1 + 2, cy1 + 2), tuple(int(c) for c in VERMELHO), 3, cv2.LINE_AA)
    return bg


# ------------------------------------------------------------------ mapas
def prep_mapa(npy, caixa, suav=1, fechar=True):
    p = np.load(npy if os.path.isabs(npy) else os.path.join(BASE, "mapas", npy)).astype(np.float64)
    if suav > 1:
        pad = np.r_[p[-suav:], p, p[:suav]] if fechar else np.r_[p[:suav][::-1], p, p[-suav:][::-1]]
        ker = np.ones(suav) / suav
        p = np.c_[np.convolve(pad[:, 0], ker, "same"), np.convolve(pad[:, 1], ker, "same")][suav:-suav]
    if fechar:
        p = np.r_[p, p[:1]]
    p = p - p.min(0)
    s = min(caixa[2] / max(p[:, 0].max(), 1), caixa[3] / max(p[:, 1].max(), 1))
    p = p * s
    p += np.array([caixa[0] + (caixa[2] - p[:, 0].max()) / 2, caixa[1] + (caixa[3] - p[:, 1].max()) / 2])
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return p, seg / seg[-1]


def desenha_mapa(f, mapa, prog, cor, esp=10, brilho=True):
    p, frac = mapa
    n = max(2, int(np.searchsorted(frac, prog)))
    pts = (p[:n] * 4).astype(np.int32)  # shift=2 → subpixel
    if brilho:
        g = np.zeros((H // 4, W // 4, 3), np.uint8)
        cv2.polylines(g, [(p[:n]).astype(np.int32) // 4], False, cor, max(2, esp * 3 // 4), cv2.LINE_AA)
        g = cv2.GaussianBlur(g, (0, 0), 4)
        g = cv2.resize(g, (W, H)) // 2
        cv2.add(f, g, dst=f)
    cv2.polylines(f, [pts], False, (0, 0, 0), esp + 6, cv2.LINE_AA, shift=2)
    cv2.polylines(f, [pts], False, cor, esp, cv2.LINE_AA, shift=2)
    if prog < 1:
        cv2.circle(f, tuple((pts[-1] // 4).tolist()), esp + 6, (255, 255, 255), -1, cv2.LINE_AA)


def cor(nome):
    return {"branco": (235, 235, 240), "vermelho": tuple(int(c) for c in VERMELHO), "cinza": (150, 150, 160)}.get(nome, (235, 235, 240))


def fmt_num(v, casas, suf):
    s = f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + suf


# ------------------------------------------------------------------ beats
class Beat:
    def __init__(self, b, cred_padrao=""):
        self.b = b
        self.tipo = b["tipo"]
        self.cred = credito(b.get("cred", cred_padrao))
        self.chip = chip(b["chip"]) if b.get("chip") else None
        tp = self.tipo
        if tp == "foto" or tp == "foto_contida":
            self.img = foto(b["img"])
            self.tit = titulo(b["titulo"], maior=b.get("maior", 110), y=b.get("y", 760), sub=b.get("sub")) if b.get("titulo") else None
        elif tp == "card":
            self.tit = titulo(b["titulo"], maior=b.get("maior", 190), tag=b.get("tag"), sub=b.get("sub"))
            self.img = foto(b["img"]) if b.get("img") else None
        elif tp == "texto":
            self.tit = titulo(b["titulo"], maior=b.get("maior", 140), sub=b.get("sub"), tag=b.get("tag"), max_l=b.get("max_l", 3))
            self.img = foto(b["img"]) if b.get("img") else None
        elif tp == "mapa":
            self.mapa = prep_mapa(b["npy"], b.get("caixa", (860, 130, 960, 820)), b.get("suav", 1), b.get("fechar", True))
            self.rot = b.get("rotulo", "")
        elif tp == "lado":
            self.ma = prep_mapa(b["a"]["npy"], b["a"].get("caixa", (110, 290, 760, 600)), b["a"].get("suav", 1), b["a"].get("fechar", True))
            self.mb = prep_mapa(b["b"]["npy"], b["b"].get("caixa", (1060, 380, 460, 420)), b["b"].get("suav", 1), b["b"].get("fechar", True))
        elif tp == "mapa_img":
            src = cv2.imread(os.path.join(BASE, "fotos", b["png"]), cv2.IMREAD_UNCHANGED)
            al = src[:, :, 3].astype(np.float32) / 255 if src.shape[2] == 4 else 1 - cv2.cvtColor(src, cv2.COLOR_BGR2GRAY) / 255.0
            if src.shape[2] == 4:
                al = al * (src[:, :, :3].max(2) < 120)
            cx, cy, cw, ch = b.get("caixa", (820, 220, 1000, 640))
            k = min(cw / al.shape[1], ch / al.shape[0])
            al = cv2.resize(al.astype(np.float32), (int(al.shape[1] * k), int(al.shape[0] * k)), interpolation=cv2.INTER_AREA)
            full = np.zeros((H, W), np.float32)
            x0 = cx + (cw - al.shape[1]) // 2
            y0 = cy + (ch - al.shape[0]) // 2
            full[y0:y0 + al.shape[0], x0:x0 + al.shape[1]] = al
            full = cv2.dilate(full, np.ones((3, 3), np.uint8))
            self.mask = full
            g = cv2.GaussianBlur(cv2.resize(full, (W // 4, H // 4)), (0, 0), 5)
            self.glow = cv2.resize(g, (W, H))
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            ang = (np.arctan2(yy - (y0 + al.shape[0] / 2), xx - (x0 + al.shape[1] / 2)) + np.pi) / (2 * np.pi)
            self.ang = ang
            self.rot = b.get("rotulo", "")
        elif tp == "numero":
            self.img = foto(b["img"]) if b.get("img") else None
        elif tp == "linha":
            self.itens = b["itens"]

    def frame(self, lt, dur):
        b, tp = self.b, self.tipo
        if tp == "foto":
            s0, s1 = b.get("s0", 1.04), b.get("s1", 1.14)
            fx0, fy0 = b.get("fx0", 0.5), b.get("fy0", 0.5)
            fx1, fy1 = b.get("fx1", fx0), b.get("fy1", fy0)
            k = ease_io(lt / max(dur, 0.1))
            f = cover(self.img, s0 + (s1 - s0) * k, fx0 + (fx1 - fx0) * k, fy0 + (fy1 - fy0) * k)
            if self.tit or self.chip:
                escurecer(f, 0.8 if self.tit else 0.5)
            if self.tit:
                a = ease((lt - 0.25) / 0.45)
                self.tit.sobre(f, a, dy=int(50 * (1 - a)))
        elif tp == "foto_contida":
            f = foto_contida(self.img, lt, dur)
            if self.tit:
                escurecer(f, 0.8)
                a = ease((lt - 0.25) / 0.45)
                self.tit.sobre(f, a, dy=int(50 * (1 - a)))
        elif tp == "card":
            if self.img is not None:
                f = cover(self.img, 1.15 + 0.05 * lt / dur, 0.5, 0.5)
                f = cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 4)
                f = (cv2.resize(f, (W, H)) * 0.35).astype(np.uint8)
                cv2.addWeighted(f, 0.6, fundo_animado(lt), 0.4, 0, dst=f)
            else:
                f = fundo_animado(lt)
            a = ease(lt / 0.35)
            self.tit.sobre(f, a, dx=int(-160 * (1 - a)))
            # barra vermelha que cresce
            wbar = int(ease((lt - 0.2) / 0.6) * 420)
            if wbar > 0:
                cv2.rectangle(f, ((W - 420) // 2, 900), ((W - 420) // 2 + wbar, 908), tuple(int(c) for c in VERMELHO), -1)
        elif tp == "texto":
            if self.img is not None:
                f = cover(self.img, 1.1 + 0.06 * lt / dur)
                f = (f * 0.32).astype(np.uint8)
            else:
                f = fundo_animado(lt)
            a = ease(lt / 0.4)
            s = 1.08 - 0.08 * a
            self.tit.sobre(f, a, dy=int(30 * (1 - a)))
        elif tp == "mapa":
            f = fundo_animado(lt)
            prog = ease(lt / b.get("t_desenho", min(3.6, dur * 0.7)))
            desenha_mapa(f, self.mapa, prog, cor(b.get("cor", "branco")), b.get("esp", 10))
            im, d = nova()
            if b.get("km"):
                d.text((120, 360), fmt_num(b["km"] * prog, 1, " KM"), font=fonte("blackit", 150), fill=BRANCO + (255,))
            if self.rot:
                d.text((126, 545), self.rot, font=fonte("bold", 48), fill=(230, 230, 235, 255))
            if b.get("rotulo2"):
                d.text((126, 610), b["rotulo2"], font=fonte("semi", 40), fill=(180, 180, 190, 255))
            Camada(im).sobre(f, ease(lt / 0.3))
        elif tp == "mapa_img":
            f = fundo_animado(lt)
            prog = ease(lt / b.get("t_desenho", min(3.6, dur * 0.7)))
            vis = (self.ang <= prog * 1.0001).astype(np.float32) if prog < 1 else 1.0
            m = self.mask * vis
            gl = self.glow * vis * 0.6
            cr = np.array(cor(b.get("cor", "branco")), np.float32)
            ff = f.astype(np.float32)
            ff = ff + gl[:, :, None] * cr * 0.8
            ff = ff * (1 - m[:, :, None]) + m[:, :, None] * cr
            f = np.clip(ff, 0, 255).astype(np.uint8)
            im, d = nova()
            if b.get("km"):
                d.text((120, 360), fmt_num(b["km"] * prog, 1, " KM"), font=fonte("blackit", 150), fill=BRANCO + (255,))
            if self.rot:
                d.text((126, 545), self.rot, font=fonte("bold", 48), fill=(230, 230, 235, 255))
            if b.get("rotulo2"):
                d.text((126, 610), b["rotulo2"], font=fonte("semi", 40), fill=(180, 180, 190, 255))
            Camada(im).sobre(f, ease(lt / 0.3))
        elif tp == "lado":
            f = fundo_animado(lt)
            A, B = b["a"], b["b"]
            desenha_mapa(f, self.ma, ease(lt / 1.2), cor(A.get("cor", "cinza")), 7, brilho=False)
            prog = ease((lt - 1.0) / 2.6)
            desenha_mapa(f, self.mb, max(prog, 0.002), cor(B.get("cor", "vermelho")), 10)
            im, d = nova()
            fb = fonte("blackit", 92)
            d.text((130, 150), A["ano"], font=fonte("bold", 44), fill=(170, 170, 180, 255))
            d.text((130, 195), fmt_num(A["km"], 1, " KM"), font=fb, fill=(200, 200, 205, 255))
            d.text((1010, 150), B["ano"], font=fonte("bold", 44), fill=VERMELHO + (255,))
            d.text((1010, 195), fmt_num(B["km"] * prog, 1, " KM"), font=fb, fill=BRANCO + (255,))
            d.line([(W // 2 - 20, 170), (W // 2 - 20, 880)], fill=(70, 70, 80, 255), width=3)
            if prog > 0.95 and b.get("msg"):
                fs = fonte("bold", 46)
                d.text(((W - d.textlength(b["msg"], font=fs)) // 2, 940), b["msg"], font=fs, fill=BRANCO + (255,))
            Camada(im).sobre(f, ease(lt / 0.3))
        elif tp == "numero":
            if self.img is not None:
                f = cover(self.img, 1.12 + 0.08 * lt / dur, b.get("fx", 0.5), b.get("fy", 0.5))
                f = cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4)), (0, 0), 1.5)
                f = (cv2.resize(f, (W, H)) * 0.3).astype(np.uint8)
            else:
                f = fundo_animado(lt)
            prog = ease(lt / b.get("t_conta", 1.6))
            v = b["valor"] * prog if b.get("conta", True) else b["valor"]
            im, d = nova()
            txt = b.get("texto") or fmt_num(v, b.get("casas", 0), b.get("suf", ""))
            fb = fonte("blackit", b.get("tam", 230))
            tw = d.textlength(txt, font=fb)
            d.text(((W - tw) // 2, 300), txt, font=fb, fill=BRANCO + (255,))
            fs = fonte("bold", 58)
            r = b.get("rotulo", "")
            d.text(((W - d.textlength(r, font=fs)) // 2, 600), r, font=fs, fill=VERMELHO + (255,), stroke_width=3, stroke_fill=(0, 0, 0, 200))
            if b.get("sub"):
                f2 = fonte("semi", 42)
                d.text(((W - d.textlength(b["sub"], font=f2)) // 2, 690), b["sub"], font=f2, fill=(215, 215, 220, 255))
            a = ease(lt / 0.3)
            Camada(im).sobre(f, a, dy=int(40 * (1 - a)))
        elif tp == "linha":  # linha do tempo
            f = fundo_animado(lt)
            n = len(self.itens)
            x0, x1, y = 200, W - 200, 560
            prog = ease(lt / max(dur * 0.8, 0.5))
            cv2.line(f, (x0, y), (x0 + int((x1 - x0) * prog), y), (90, 90, 100), 6, cv2.LINE_AA)
            im, d = nova()
            for i, (ano, txt) in enumerate(self.itens):
                xi = x0 + (x1 - x0) * i / max(n - 1, 1)
                ap = ease((prog * (n - 1) - i + 0.3) / 0.4) if n > 1 else 1
                if ap <= 0:
                    continue
                al = int(255 * ap)
                d.ellipse([xi - 18, y - 18, xi + 18, y + 18], fill=VERMELHO + (al,))
                fa = fonte("blackit", 70)
                d.text((xi - d.textlength(ano, font=fa) / 2, y - 130), ano, font=fa, fill=BRANCO + (al,))
                fs = fonte("bold", 34)
                for j, ln in enumerate(txt.split("\n")):
                    d.text((xi - d.textlength(ln, font=fs) / 2, y + 50 + j * 44), ln, font=fs, fill=(225, 225, 230, al))
            Camada(im).sobre(f)
        else:
            raise ValueError(tp)
        if self.chip:
            a = ease((lt - 0.5) / 0.4)
            self.chip.sobre(f, a, dx=int(-60 * (1 - a)))
        self.cred.sobre(f, 0.95)
        return f


# ------------------------------------------------------------------ transições
_YY, _XX = None, None


def grade():
    global _YY, _XX
    if _YY is None:
        _YY, _XX = np.mgrid[0:H, 0:W].astype(np.int32)
    return _YY, _XX


def transicao(tipo, A, B, p, seed=0):
    if tipo == "corte":
        return B if p >= 0.5 else A
    if tipo == "fade":
        return cv2.addWeighted(A, 1 - ease_io(p), B, ease_io(p), 0)
    if tipo == "whip":
        off = int(ease_io(p) * W)
        f = np.empty_like(A)
        f[:, :W - off] = A[:, off:]
        f[:, W - off:] = B[:, :off]
        k = int(90 * math.sin(math.pi * p)) * 2 + 1
        return cv2.blur(f, (k, 1)) if k > 1 else f
    if tipo == "wipe":
        yy, xx = grade()
        x = (p * 1.4 - 0.2) * (W + H)
        d = xx + (yy * 0.6).astype(np.int32) - int(x)
        f = np.where((d < 0)[:, :, None], B, A)
        f[np.abs(d) < 90] = R8
        return f
    if tipo == "punch":
        if p < 0.5:
            s = 1 + 0.6 * ease(p * 2)
            f = cv2.warpAffine(A, cv2.getRotationMatrix2D((W / 2, H / 2), 0, s), (W, H))
            return cv2.addWeighted(f, 1 - p, np.full_like(f, 255), p * 0.6, 0)
        s = 1.25 - 0.25 * ease((p - 0.5) * 2)
        return cv2.warpAffine(B, cv2.getRotationMatrix2D((W / 2, H / 2), 0, s), (W, H))
    if tipo == "faixas":
        yy, xx = grade()
        tira = ((xx + yy) // 120) % 2
        lim = (p * 1.3 - 0.15) * (W + H)
        return np.where((((xx + yy) + tira * 300) < lim)[:, :, None], B, A)
    if tipo == "glitch":
        f = (B if p > 0.5 else A).copy()
        k = int(40 * math.sin(math.pi * p))
        f[:, :, 0] = np.roll(f[:, :, 0], k, 1)
        f[:, :, 2] = np.roll(f[:, :, 2], -k, 1)
        rng = np.random.default_rng(seed)
        for _ in range(6):
            y = int(rng.integers(0, H - 60))
            f[y:y + 40] = np.roll(f[y:y + 40], int(rng.integers(-120, 120)), 1)
        fl = 0.5 * math.sin(math.pi * p)
        return cv2.addWeighted(f, 1 - fl, np.full_like(f, 255), fl, 0)
    if tipo == "flash":
        f = A if p < 0.5 else B
        fl = math.sin(math.pi * p)
        return cv2.addWeighted(f, 1 - fl * 0.85, np.full_like(f, 255), fl * 0.85, 0)
    raise ValueError(tipo)


# ------------------------------------------------------------------ áudio
def trilha(total, cortes, voz, saida, inicio_voz=0.0, fim_extra=0.0):
    sr = 44100
    n = int((total + 0.05) * sr)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(1)
    tt = np.arange(n) / sr
    # cama grave discreta
    out += 0.025 * np.sin(2 * np.pi * 55 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * tt))
    for c, tipo in cortes:
        if tipo in ("corte", "fade"):
            continue
        m = int(0.6 * sr)
        ru = np.convolve(rng.standard_normal(m).astype(np.float32), np.ones(30) / 30, "same")
        w = ru * np.sin(np.linspace(0, np.pi, m)) ** 2 * 0.5
        i0 = max(int((c - 0.3) * sr), 0)
        seg = out[i0:i0 + m]
        seg += w[:len(seg)]
        if tipo in ("punch", "glitch", "flash"):
            k = int(0.35 * sr)
            imp = np.sin(2 * np.pi * np.linspace(90, 40, k) * np.arange(k) / sr) * np.exp(-np.arange(k) / (0.08 * sr))
            j0 = int(c * sr)
            seg = out[j0:j0 + k]
            seg += 0.35 * imp[:len(seg)].astype(np.float32)
    out = np.clip(out, -1, 1)
    import wave
    tmp = saida + ".sfx.wav"
    with wave.open(tmp, "wb") as wv:
        wv.setnchannels(1)
        wv.setsampwidth(2)
        wv.setframerate(sr)
        wv.writeframes((out * 32767).astype(np.int16).tobytes())
    return tmp


# ------------------------------------------------------------------ montagem
def montar(cfg_path, saida, previas=None):
    cfg = json.load(open(cfg_path))
    audio = cfg["audio"] if os.path.isabs(cfg["audio"]) else os.path.join(BASE, cfg["audio"])
    beats_cfg = cfg["beats"]
    pre = cfg.get("pre", 0.0)   # silêncio antes da voz (para o card respirar)
    pos = cfg.get("pos", 0.6)   # depois da voz
    fins_voz = cfg.get("tempos") or tempos_auto([b["txt"] for b in beats_cfg], audio)
    fins = [pre + x for x in fins_voz]
    fins[-1] += pos
    total = fins[-1]
    ini = [0.0] + fins[:-1]
    beats = [Beat(b, cfg.get("cred", "")) for b in beats_cfg]
    trans = [b.get("trans", "fade") for b in beats_cfg[1:]]
    print("tempos:", [round(x, 2) for x in fins], "total", round(total, 1))
    if previas:
        os.makedirs(previas, exist_ok=True)
        for i, bt in enumerate(beats):
            dur = fins[i] - ini[i]
            f = bt.frame(min(dur * 0.6, 3.0), dur)
            marca(f)
            Image.fromarray(f).resize((960, 540)).save(os.path.join(previas, f"b{i:02d}.jpg"), quality=85)
        return fins
    n_tot = int(round(total * FPS))
    sfx = trilha(total, list(zip(ini[1:], trans)), audio, saida)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio, "-i", sfx,
           "-filter_complex", f"[1:a]adelay={int(pre*1000)}:all=1,apad[v];[2:a]volume=0.55[s];[v][s]amix=inputs=2:duration=longest:normalize=0,atrim=0:{total:.3f}[a]",
           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", saida]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    fade_in = cfg.get("fade_in", 0.0)
    fade_out = cfg.get("fade_out", 0.0)
    for fi in range(n_tot):
        t = fi / FPS
        i = min(int(np.searchsorted(fins, t, side="right")), len(beats) - 1)
        lt, dur = t - ini[i], fins[i] - ini[i]
        f = None
        # transição na entrada deste beat
        if i > 0 and lt < TR / 2:
            A = beats[i - 1].frame(t - ini[i - 1], fins[i - 1] - ini[i - 1])
            B = beats[i].frame(lt, dur)
            f = transicao(trans[i - 1], A, B, 0.5 + lt / TR, seed=fi)
        elif i < len(beats) - 1 and fins[i] - t < TR / 2:
            A = beats[i].frame(lt, dur)
            B = beats[i + 1].frame(0.0, fins[i + 1] - fins[i])
            f = transicao(trans[i], A, B, 0.5 - (fins[i] - t) / TR, seed=fi)
        else:
            f = beats[i].frame(lt, dur)
        f = np.ascontiguousarray(f)
        marca(f)
        if t < fade_in:
            f = (f * (t / fade_in)).astype(np.uint8)
        if fade_out and t > total - fade_out:
            f = (f * max(0, (total - t) / fade_out)).astype(np.uint8)
        pr.stdin.write(f.tobytes())
    pr.stdin.close()
    pr.wait()
    os.remove(sfx)
    return fins


if __name__ == "__main__":
    a = sys.argv[1:]
    prev = None
    if "--previas" in a:
        k = a.index("--previas")
        prev = a[k + 1]
        del a[k:k + 2]
    montar(a[0], a[1] if len(a) > 1 else "/tmp/x.mp4", prev)
