#!/usr/bin/env python3
"""Gera o vídeo diário vertical do FastGrid (1080x1920, 30 fps) a partir da narração.

Uso:
    python3 videos/gerar_diario.py roteiro.json narracao.mp3 saida.mp4
    python3 videos/gerar_diario.py roteiro.json --previas pasta/   (um quadro de cada tela)

roteiro.json:
{
  "quadro": "CARRO DA SEMANA",            # etiqueta vermelha no topo de cada tela
  "telas": [                               # uma tela por parágrafo da narração, na ordem
    {"titulo": "WILLIAMS *FW14B*", "apoio": "Tão avançado que foi proibido"},
    ...
    {"final": true, "titulo": "QUAL O PRÓXIMO CARRO DA SEMANA?"}
  ],
  "tempos": [4.1, 9.8, ...]                # opcional: fim de cada tela em segundos.
}                                          # Sem "tempos", o script acha as pausas da narração
                                           # (ffmpeg silencedetect) e divide uma tela por parágrafo.
Palavras entre *asteriscos* no título saem em vermelho.
Identidade: fundo escuro com brilho vermelho nos cantos, faixas diagonais, marca FASTGRID,
fonte Inter, vermelho (225, 6, 0) — a mesma dos vídeos das semanas 1 e 2.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
VERMELHO = (225, 6, 0)
BRANCO = (255, 255, 255)
CINZA_TXT = (200, 200, 205)
MARGEM = 90
FONT_DIR = "/usr/share/fonts/opentype/inter"
FONTES = {
    "black": "InterDisplay-Black.otf",
    "blackit": "InterDisplay-BlackItalic.otf",
    "bold": "Inter-Bold.otf",
    "semi": "Inter-SemiBold.otf",
}
_cache = {}


def fonte(peso, tam):
    k = (peso, tam)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(os.path.join(FONT_DIR, FONTES[peso]), tam)
    return _cache[k]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- fundo
def fundo_base():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32)
    img[:] = (13, 13, 17)
    for cx, cy, r, a in [(W * 1.05, -100, 900, 0.55), (-120, H + 80, 1000, 0.5)]:
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
        g = np.clip(1 - d, 0, 1) ** 2 * a
        img += g[..., None] * np.array([120, 8, 8], np.float32)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    # marca FASTGRID no topo
    d.polygon([(MARGEM, 102), (MARGEM + 30, 102), (MARGEM + 22, 124), (MARGEM - 8, 124)], fill=VERMELHO)
    d.text((MARGEM + 40, 92), "FASTGRID", font=fonte("blackit", 38), fill=BRANCO)
    d.line([(MARGEM - 8, 160), (W - MARGEM, 160)], fill=(60, 60, 66), width=2)
    return base


def camada_listras():
    """Listras diagonais finas, mais altas que a tela, para rolar devagar."""
    alt = H + 400
    im = Image.new("RGBA", (W, alt), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(-40, 40):
        x0 = i * 90
        d.line([(x0, alt), (x0 + alt * 0.35, 0)], fill=(255, 255, 255, 9), width=2)
    return im


# ---------------------------------------------------------------- texto
def tokens(titulo):
    """'WILLIAMS *FW14B*' -> [('WILLIAMS', False), ('FW14B', True)]"""
    out = []
    for parte in re.split(r"(\*[^*]+\*)", titulo):
        if not parte:
            continue
        red = parte.startswith("*")
        for w in parte.strip("*").split():
            if out and all(c in "?!.,:;" for c in w):
                out[-1] = (out[-1][0] + w, out[-1][1])  # pontuação gruda na palavra anterior
            else:
                out.append((w, red))
    return out


def quebrar_tokens(toks, f, larg, d):
    linhas, atual = [], []
    for w, r in toks:
        teste = " ".join(x for x, _ in atual + [(w, r)])
        if d.textlength(teste, font=f) <= larg or not atual:
            atual.append((w, r))
        else:
            linhas.append(atual)
            atual = [(w, r)]
    if atual:
        linhas.append(atual)
    return linhas


def render_titulo(titulo, maior=150, menor=78, max_l=4, larg=W - 2 * MARGEM):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    toks = tokens(titulo)
    for t in range(maior, menor - 1, -6):
        f = fonte("blackit", t)
        linhas = quebrar_tokens(toks, f, larg, d)
        if len(linhas) <= max_l and all(d.textlength(" ".join(w for w, _ in l), font=f) <= larg for l in linhas):
            break
    imgs = []
    esp = d.textlength(" ", font=f)
    for l in linhas:
        wl = int(sum(d.textlength(w, font=f) for w, _ in l) + esp * (len(l) - 1)) + 30
        im = Image.new("RGBA", (wl, int(f.size * 1.18)), (0, 0, 0, 0))
        di = ImageDraw.Draw(im)
        x = 6
        for w, r in l:
            di.text((x, 0), w, font=f, fill=(VERMELHO if r else BRANCO) + (255,))
            x += di.textlength(w, font=f) + esp
        imgs.append(im)
    return imgs, int(f.size * 1.02)


def render_linhas(texto, peso, tam, cor, larg=W - 2 * MARGEM - 40, max_l=3):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for t in range(tam, 34, -4):
        f = fonte(peso, t)
        linhas, atual = [], ""
        for w in texto.split():
            teste = (atual + " " + w).strip()
            if d.textlength(teste, font=f) <= larg or not atual:
                atual = teste
            else:
                linhas.append(atual)
                atual = w
        if atual:
            linhas.append(atual)
        if len(linhas) <= max_l:
            break
    out = []
    for l in linhas:
        im = Image.new("RGBA", (int(d.textlength(l, font=f)) + 10, int(f.size * 1.3)), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4, 0), l, font=f, fill=cor + (255,))
        out.append(im)
    return out, int(f.size * 1.32)


def render_tag(texto):
    f = fonte("black", 40)
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    w = int(d.textlength(texto, font=f)) + 56
    im = Image.new("RGBA", (w + 24, 76), (0, 0, 0, 0))
    di = ImageDraw.Draw(im)
    di.polygon([(14, 0), (w + 24, 0), (w + 10, 76), (0, 76)], fill=VERMELHO + (255,))
    di.text((40, 12), texto, font=f, fill=BRANCO + (255,))
    return im


def alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


# ---------------------------------------------------------------- telas
class Tela:
    def __init__(self, cfg, tela):
        self.final = tela.get("final", False)
        self.tag = render_tag(cfg["quadro"]) if not self.final else None
        self.titulo, self.passo = render_titulo(tela["titulo"], maior=140 if self.final else 150)
        apoio = tela.get("apoio", "")
        self.apoio, self.passo2 = render_linhas(apoio, "semi", 50, CINZA_TXT) if apoio else ([], 0)
        if self.final:
            self.cta, _ = render_linhas("COMENTA AÍ", "black", 84, VERMELHO, max_l=1)
            self.segue, self.passo3 = render_linhas("Segue o @fast_grid pra não perder nada", "bold", 46, BRANCO, max_l=2)
        # altura do bloco para centralizar
        h = len(self.titulo) * self.passo + 60 + len(self.apoio) * self.passo2
        if self.tag:
            h += 76 + 60
        if self.final:
            h += 160 + 2 * 64
        self.y0 = int(840 - h / 2)

    def desenhar(self, img, d, t):
        y = self.y0
        cx = W // 2
        if self.tag:
            q = ease(t / 0.3)
            if q > 0:
                im = alpha(self.tag, q)
                img.paste(im, (cx - im.width // 2, int(y - (1 - q) * 30)), im)
            y += 76 + 60
        for i, li in enumerate(self.titulo):
            q = ease((t - 0.12 - i * 0.08) / 0.35)
            if q > 0:
                im = alpha(li, q)
                img.paste(im, (cx - im.width // 2, int(y + (1 - q) * 60)), im)
            y += self.passo
        y += 44
        q = ease((t - 0.45) / 0.3)
        if q > 0:
            w = int(150 * q)
            d.rectangle([cx - w // 2, y, cx + w // 2, y + 10], fill=VERMELHO)
        y += 50
        for i, li in enumerate(self.apoio):
            q = ease((t - 0.6 - i * 0.08) / 0.35)
            if q > 0:
                im = alpha(li, q)
                img.paste(im, (cx - im.width // 2, int(y + (1 - q) * 30)), im)
            y += self.passo2
        if self.final:
            y += 30
            q = ease((t - 0.6) / 0.35)
            if q > 0:
                im = alpha(self.cta[0], q)
                esc = 1 + 0.25 * (1 - q)
                im = im.resize((int(im.width * esc), int(im.height * esc)), Image.BILINEAR)
                img.paste(im, (cx - im.width // 2, y), im)
            y += 150
            for i, li in enumerate(self.segue):
                q = ease((t - 1.0 - i * 0.1) / 0.4)
                if q > 0:
                    im = alpha(li, q)
                    img.paste(im, (cx - im.width // 2, y), im)
                y += self.passo3


def wipe(d, t):
    p = t / 0.32
    if p >= 1:
        return
    x = -700 + p * (W + 1400)
    d.polygon([(x, 0), (x + 280, 0), (x - 420, H), (x - 700, H)], fill=VERMELHO)


# ---------------------------------------------------------------- tempo
def duracao(audio):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def pausas(audio, db=-30, minimo=0.12):
    r = subprocess.run(["ffmpeg", "-i", audio, "-af", f"silencedetect=noise={db}dB:d={minimo}", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [((a + b) / 2, b - a) for a, b in zip(ini, fim)]


def tempos_auto(paragrafos, audio):
    """Fim de cada tela: a pausa mais próxima do ponto esperado pela proporção de caracteres."""
    total = duracao(audio)
    ps = pausas(audio)
    chars = [len(p) for p in paragrafos]
    soma = sum(chars)
    fins, acum, usado = [], 0, -1.0
    for c in chars[:-1]:
        acum += c
        alvo = total * acum / soma
        cands = [(abs(m - alvo) - min(dur, 0.8), m) for m, dur in ps if m > usado + 1.0]
        m = min(cands)[1] if cands else alvo
        if abs(m - alvo) > 3.0:
            m = alvo
        fins.append(round(m, 2))
        usado = m
    fins.append(round(total, 2))
    return fins


# ---------------------------------------------------------------- render
def montar(cfg, audio, saida, previas=None):
    telas = [Tela(cfg, t) for t in cfg["telas"]]
    base = fundo_base()
    listras = camada_listras()
    if previas:
        os.makedirs(previas, exist_ok=True)
        for i, tl in enumerate(telas):
            img = base.copy()
            img.paste(listras.crop((0, 200, W, 200 + H)), (0, 0), listras.crop((0, 200, W, 200 + H)))
            tl.desenhar(img, ImageDraw.Draw(img), 2.5)
            img.save(os.path.join(previas, f"tela_{i:02d}.jpg"), quality=88)
        return
    fins = cfg["tempos"]
    total = fins[-1]
    n_tot = round(total * FPS)
    tmp = saida[:-4] + ".mudo.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    k_tela, ini = 0, 0.0
    for k in range(n_tot):
        tg = k / FPS
        while k_tela < len(fins) - 1 and tg >= fins[k_tela]:
            ini = fins[k_tela]
            k_tela += 1
        t = tg - ini
        img = base.copy()
        off = int(400 - (tg * 22) % 400)
        cam = listras.crop((0, off, W, off + H))
        img.paste(cam, (0, 0), cam)
        d = ImageDraw.Draw(img)
        telas[k_tela].desenhar(img, d, t)
        # barra de progresso
        d.rectangle([MARGEM, 1560, W - MARGEM, 1566], fill=(50, 50, 56))
        d.rectangle([MARGEM, 1560, MARGEM + int((W - 2 * MARGEM) * tg / total), 1566], fill=VERMELHO)
        if k_tela > 0:
            wipe(d, t)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg falhou")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida],
                   check=True)
    os.remove(tmp)


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    if sys.argv[2] == "--previas":
        montar(cfg, None, None, previas=sys.argv[3])
    else:
        audio = sys.argv[2]
        if "tempos" not in cfg:
            cfg["tempos"] = tempos_auto(cfg["paragrafos"], audio)
            print("tempos:", cfg["tempos"])
        montar(cfg, audio, sys.argv[3])
