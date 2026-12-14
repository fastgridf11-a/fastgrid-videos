#!/usr/bin/env python3
"""Vídeo curto do FastGrid com FOTOS em movimento (1080x1920, 30 fps).

Uso: python3 gerar_fotos.py roteiro.json narracao.mp3 saida.mp4 [--previas pasta/]

roteiro.json:
{
  "tag": "VOCÊ SABIA?",
  "beats": [                        # um beat por trecho da narração, na ordem
    {"foto": "fotos/x.jpg", "foco": [0.5, 0.5], "zoom": [1.0, 1.12],
     "titulo": "O CARRO *VENTILADOR*", "apoio": "Brabham BT46B · 1978",
     "fala": "texto do trecho da narração"},
    ...
    {"final": true, "foto": "...", "titulo": "GENIALIDADE OU *TRAPAÇA?*", "fala": "..."}
  ],
  "creditos": {"fotos/x.jpg": "Foto: Autor · CC BY-SA 4.0 · Wikimedia Commons"},
  "tempos": [..]                    # opcional
}
Layout: fundo = a própria foto desfocada e escura; no meio, a foto inteira com zoom lento
(Ken Burns) e "soco" de zoom + flash a cada troca; título grande acima, apoio abaixo,
barra de progresso, marca FASTGRID e crédito da foto.
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerar_diario import (BRANCO, VERMELHO, W, H, FPS, fonte, render_titulo, render_linhas,
                          render_tag, tempos_auto, duracao, ease)

BAND_TOP = 620
BAND_H = 1000


def carregar(caminho):
    im = cv2.imread(caminho, cv2.IMREAD_COLOR)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def fundo_borrado(src):
    h, w = src.shape[:2]
    s = max(W / w, H / h) / 4
    peq = cv2.resize(src, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_AREA)
    y0 = (peq.shape[0] - H // 4) // 2
    x0 = (peq.shape[1] - W // 4) // 2
    peq = peq[max(0, y0):max(0, y0) + H // 4, max(0, x0):max(0, x0) + W // 4]
    peq = cv2.GaussianBlur(peq, (0, 0), 9)
    big = cv2.resize(peq, (W, H), interpolation=cv2.INTER_LINEAR)
    big = (big.astype(np.uint16) * 70 // 255).astype(np.uint8)
    # vinheta vermelha sutil embaixo
    grad = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    tint = np.array(VERMELHO, np.float32)[None, None, :]
    big = np.clip(big.astype(np.float32) * (1 - 0.25 * grad) + tint * 0.10 * grad, 0, 255).astype(np.uint8)
    return big


def faixa_foto(src, foco, s, band_h):
    """Recorte da foto com zoom s (1 = largura inteira) em volta do foco, no tamanho W x band_h."""
    h, w = src.shape[:2]
    base = W / w
    k = base * s
    cw, ch = W / k, band_h / k  # janela na foto original
    if ch > h:  # foto baixa demais pra faixa: preenche pela altura
        k = band_h / h * s
        cw, ch = W / k, band_h / k
    fx, fy = foco[0] * w, foco[1] * h
    x0 = min(max(fx - cw / 2, 0), max(w - cw, 0))
    y0 = min(max(fy - ch / 2, 0), max(h - ch, 0))
    M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(src, M, (W, band_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def camada_texto(beat, tag, credito, band_h):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # marca
    fg = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fg.png")).convert("RGBA").resize((96, 96), Image.LANCZOS)
    lay.alpha_composite(fg, (52, 44))
    final = beat.get("final")
    if final:
        linhas, passo = render_titulo(beat["titulo"], maior=150, menor=90, max_l=4)
        y = 520
        for im in linhas:
            lay.alpha_composite(im, ((W - im.width) // 2, y))
            y += passo
        y += 40
        f = fonte("black", 64)
        t = "COMENTA AÍ 👇".replace(" 👇", "")
        d.text(((W - d.textlength(t, font=f)) // 2, y), t, font=f, fill=VERMELHO + (255,))
        y += 100
        f2 = fonte("bold", 44)
        t2 = "Segue o @fast_grid"
        d.text(((W - d.textlength(t2, font=f2)) // 2, y), t2, font=f2, fill=BRANCO + (255,))
    else:
        tg = render_tag(tag)
        lay.alpha_composite(tg, ((W - tg.width) // 2, 140))
        linhas, passo = render_titulo(beat["titulo"], maior=112, menor=72, max_l=3)
        bloco = passo * len(linhas)
        y = 240 + (BAND_TOP - 40 - 240 - bloco) // 2
        for im in linhas:
            lay.alpha_composite(im, ((W - im.width) // 2, y))
            y += passo
        if beat.get("apoio"):
            # degradê escuro no pé da foto + texto por cima
            g = np.zeros((260, W, 4), np.uint8)
            g[:, :, 3] = (np.linspace(0, 1, 260) ** 1.3 * 215).astype(np.uint8)[:, None]
            lay.alpha_composite(Image.fromarray(g), (0, BAND_TOP + band_h - 260))
            ap, pa = render_linhas(beat["apoio"], "bold", 54, BRANCO, max_l=2)
            y = BAND_TOP + band_h - 40 - pa * len(ap)
            for im in ap:
                lay.alpha_composite(im, ((W - im.width) // 2, y))
                y += pa
    if credito:
        f = fonte("semi", 24)
        d.text(((W - d.textlength(credito, font=f)) // 2, H - 100), credito, font=f, fill=(190, 190, 195, 200))
    return np.array(lay)


def desenha_seta(frame, lt, sentido):
    import math
    cx, cy, r = W // 2, BAND_TOP + BAND_H // 2, 360
    sinal = -1 if sentido == "anti" else 1  # em tela, ângulo crescente = horário
    a0 = sinal * lt * 140
    span = 270 * min(1, lt / 0.6)
    a1 = a0 + sinal * span
    cor = (255, 255, 255) if sentido == "horario" else VERMELHO
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / 60)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / 60))) for i in range(61)]
    pts = np.array(pts, np.int32)
    cv2.polylines(frame, [pts], False, (0, 0, 0), 30, cv2.LINE_AA)
    cv2.polylines(frame, [pts], False, cor, 20, cv2.LINE_AA)
    ex, ey = pts[-1]
    tg = math.radians(a1 + sinal * 90)
    tip = (int(ex + 60 * math.cos(tg)), int(ey + 60 * math.sin(tg)))
    perp = math.radians(a1)
    b1 = (int(ex + 45 * math.cos(perp)), int(ey + 45 * math.sin(perp)))
    b2 = (int(ex - 45 * math.cos(perp)), int(ey - 45 * math.sin(perp)))
    tri = np.array([tip, b1, b2], np.int32)
    cv2.fillPoly(frame, [tri], cor, cv2.LINE_AA)


def blend(frame, rgba, a=1.0, dy=0):
    if dy:
        rgba = np.roll(rgba, dy, axis=0)
    al = rgba[:, :, 3:4].astype(np.uint16)
    if a < 1:
        al = (al * int(a * 256)) >> 8
    frame[:] = ((frame.astype(np.uint16) * (255 - al) + rgba[:, :, :3].astype(np.uint16) * al) // 255).astype(np.uint8)


def montar(cfg, audio, saida, previas=None):
    beats = cfg["beats"]
    fins = cfg.get("tempos") or tempos_auto([b["fala"] for b in beats], audio)
    total = duracao(audio)
    print("tempos:", fins)
    cache = {}
    prep = []
    for b in beats:
        if b["foto"] not in cache:
            src = carregar(b["foto"])
            cache[b["foto"]] = (src, fundo_borrado(src))
        src, bg = cache[b["foto"]]
        band_h = BAND_H
        if b.get("final"):
            band_h = 0
        cred = cfg.get("creditos", {}).get(b["foto"], "")
        prep.append((src, bg, band_h, camada_texto(b, cfg.get("tag", ""), cred, band_h)))

    n = int(np.ceil(total * FPS))
    if previas:
        os.makedirs(previas, exist_ok=True)
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                               "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    ini = [0.0] + fins[:-1]
    feitos = set()
    for i in range(n):
        t = i / FPS
        k = next((j for j, f in enumerate(fins) if t < f), len(fins) - 1)
        b = beats[k]
        src, bg, band_h, txt = prep[k]
        lt = t - ini[k]
        dur = max(fins[k] - ini[k], 0.1)
        frame = bg.copy()
        if band_h:
            z0, z1 = b.get("zoom", [1.0, 1.12])
            s = z0 + (z1 - z0) * min(lt / dur, 1)
            s += 0.12 * (1 - ease(lt / 0.28))  # soco de zoom na entrada
            foco = b.get("foco", [0.5, 0.5])
            if "foco2" in b:
                p = min(lt / dur, 1)
                foco = [foco[0] + (b["foco2"][0] - foco[0]) * p, foco[1] + (b["foco2"][1] - foco[1]) * p]
            fx = faixa_foto(src, foco, s, band_h)
            frame[BAND_TOP:BAND_TOP + band_h] = fx
            if b.get("seta"):
                desenha_seta(frame, lt, b["seta"])
            cv2.rectangle(frame, (0, BAND_TOP - 6), (W, BAND_TOP - 1), VERMELHO, -1)
            cv2.rectangle(frame, (0, BAND_TOP + band_h), (W, BAND_TOP + band_h + 5), VERMELHO, -1)
        a = ease(lt / 0.18)
        blend(frame, txt, a, int(40 * (1 - a)))
        # barra de progresso
        cv2.rectangle(frame, (60, H - 150), (W - 60, H - 144), (70, 70, 75), -1)
        cv2.rectangle(frame, (60, H - 150), (60 + int((W - 120) * t / total), H - 144), VERMELHO, -1)
        # flash na troca
        if k > 0 and lt < 0.12:
            fl = 0.35 * (1 - lt / 0.12)
            frame[:] = (frame.astype(np.float32) * (1 - fl) + 255 * fl).astype(np.uint8)
        if previas:
            if k not in feitos and lt > min(dur * 0.6, 1.5):
                Image.fromarray(frame).save(os.path.join(previas, f"beat{k:02d}.jpg"), quality=85)
                feitos.add(k)
        else:
            ff.stdin.write(frame.tobytes())
    if not previas:
        ff.stdin.close()
        ff.wait()


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    if "--previas" in sys.argv:
        montar(cfg, sys.argv[2], None, previas=sys.argv[sys.argv.index("--previas") + 1])
    else:
        montar(cfg, sys.argv[2], sys.argv[3])
