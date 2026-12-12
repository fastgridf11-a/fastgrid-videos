#!/usr/bin/env python3
"""Moldes de capacete para colorir do FastGrid (A4, linha preta em fundo branco).

Gera: 01 molde em branco + 3 pinturas originais (sem pilotos, marcas ou patrocínios reais).
Saída: moldes_capacete_fastgrid.pdf (4 páginas A4) e um PNG por página.
"""
import math
import cairocffi as cairo

A4 = (595.28, 841.89)  # pontos
OUT = "/home/claude/longo02/saida"


def casco(c):
    """Contorno do casco, vista lateral, frente à direita. Caixa ~ (0..1000, 0..760)."""
    c.move_to(210, 640)                                   # base traseira
    c.curve_to(150, 560, 140, 380, 230, 260)              # nuca subindo
    c.curve_to(320, 140, 520, 90, 680, 140)               # topo
    c.curve_to(800, 180, 880, 280, 890, 400)              # testa / frente
    c.curve_to(900, 500, 880, 580, 830, 640)              # queixo
    c.curve_to(790, 690, 720, 705, 650, 700)              # parte de baixo do queixo
    c.line_to(600, 690)
    c.curve_to(480, 670, 330, 670, 210, 640)              # borda inferior
    c.close_path()


def visor_abertura(c):
    """Abertura dos olhos (estreita, como na F1)."""
    c.move_to(585, 338)
    c.curve_to(680, 318, 800, 320, 878, 345)
    c.curve_to(885, 368, 885, 392, 880, 410)
    c.curve_to(800, 422, 680, 420, 595, 408)
    c.curve_to(578, 388, 576, 358, 585, 338)
    c.close_path()


def visor_peca(c):
    """Peça do visor, colada no casco."""
    c.move_to(540, 318)
    c.curve_to(660, 285, 810, 292, 886, 322)
    c.curve_to(896, 365, 896, 410, 888, 438)
    c.curve_to(800, 452, 660, 452, 560, 438)
    c.curve_to(528, 400, 526, 350, 540, 318)
    c.close_path()


def detalhes(c):
    # dobradiça do visor
    c.new_sub_path(); c.arc(522, 380, 24, 0, 2 * math.pi)
    c.new_sub_path(); c.arc(522, 380, 9, 0, 2 * math.pi)
    # aerofólio traseiro no topo
    c.move_to(250, 250); c.curve_to(290, 205, 360, 180, 420, 175)
    c.line_to(415, 200); c.curve_to(360, 207, 300, 228, 262, 265); c.close_path()
    # entradas de ar no queixo
    for i in range(4):
        y = 560 + i * 26
        c.move_to(760 - i * 6, y); c.line_to(840 - i * 10, y - 8)
    # aba na nuca (gurney) e acabamento inferior
    c.move_to(215, 600); c.curve_to(330, 630, 480, 632, 640, 655)
    # entrada de ar no topo
    c.move_to(560, 140); c.curve_to(600, 128, 640, 128, 680, 140)


def desenhar_contornos(c, lw=6):
    c.set_source_rgb(0, 0, 0)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    casco(c); c.set_line_width(lw * 1.4); c.stroke()
    visor_peca(c); c.set_line_width(lw); c.stroke()
    visor_abertura(c); c.set_line_width(lw); c.stroke()
    detalhes(c); c.set_line_width(lw * 0.8); c.stroke()


def clip_pintura(c):
    """Área pintável: casco menos a peça do visor."""
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    casco(c); visor_peca(c)
    c.clip()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)


# ---------------------------------------------------------------- pinturas
def pintura_raio(c):
    c.set_source_rgb(0, 0, 0); c.set_line_width(5)
    # raio largo atravessando o casco
    pts = [(120, 560), (420, 470), (380, 540), (720, 470), (640, 560), (700, 540), (980, 470)]
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.stroke()
    pts2 = [(120, 630), (440, 540), (400, 610), (740, 540), (660, 630), (720, 610), (980, 560)]
    c.move_to(*pts2[0])
    for p in pts2[1:]:
        c.line_to(*p)
    c.stroke()
    # estrela no topo
    cx, cy, r1, r2 = 520, 185, 34, 15
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = r1 if k % 2 == 0 else r2
        (c.move_to if k == 0 else c.line_to)(cx + r * math.cos(a), cy + r * math.sin(a))
    c.close_path(); c.stroke()


def pintura_quadriculada(c):
    c.set_source_rgb(0, 0, 0); c.set_line_width(4)
    # faixa quadriculada em curva da nuca ao queixo
    for i in range(0, 21):
        t = i / 20
        x0 = 170 + t * 720
        y0 = 520 - math.sin(t * math.pi) * 150
        c.move_to(x0, y0 - 60); c.line_to(x0 + 10, y0 + 60)
    for j in range(3):
        c.move_to(170, 460 + j * 60)
        for i in range(1, 41):
            t = i / 40
            c.line_to(170 + t * 720, 460 + j * 60 - math.sin(t * math.pi) * 150)
    c.stroke()
    # número na lateral
    c.select_font_face("Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(130); c.move_to(300, 600); c.text_path("27"); c.set_line_width(4); c.stroke()


def pintura_velocidade(c):
    c.set_source_rgb(0, 0, 0); c.set_line_width(5)
    # ondas / linhas de velocidade saindo da frente para trás
    for k in range(6):
        y = 220 + k * 70
        c.move_to(980, y - 40)
        c.curve_to(760, y + 30, 480, y - 70, 120, y + 20)
        c.stroke()
    # círculo na nuca (lugar para iniciais)
    c.new_sub_path(); c.arc(300, 430, 70, 0, 2 * math.pi); c.stroke()
    c.new_sub_path(); c.arc(300, 430, 54, 0, 2 * math.pi); c.stroke()


PAGINAS = [
    ("DESENHE SEU CAPACETE", "Molde em branco · crie a sua pintura de piloto", None),
    ("CAPACETE RAIO", "Pintura original FastGrid · pinte como quiser", pintura_raio),
    ("CAPACETE BANDEIRADA", "Pintura original FastGrid · pinte como quiser", pintura_quadriculada),
    ("CAPACETE VELOCIDADE", "Pintura original FastGrid · escreva suas iniciais no círculo", pintura_velocidade),
]


def pagina(c, titulo, sub, pintura):
    W, H = A4
    c.set_source_rgb(1, 1, 1); c.paint()
    # cabeçalho
    c.set_source_rgb(0, 0, 0)
    c.select_font_face("Sans", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(15); c.move_to(40, 50); c.show_text("FASTGRID")
    c.set_font_size(30); c.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ext = c.text_extents(titulo); c.move_to((W - ext[2]) / 2, 120); c.show_text(titulo)
    c.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(13)
    ext = c.text_extents(sub); c.move_to((W - ext[2]) / 2, 145); c.show_text(sub)
    # capacete
    c.save()
    esc = (W - 60) / 1000
    c.translate(30, 210); c.scale(esc, esc)
    if pintura:
        c.save(); clip_pintura(c); pintura(c); c.restore()
    desenhar_contornos(c)
    c.restore()
    # rodapé
    c.set_font_size(12)
    for i, l in enumerate(["Nome: ______________________________   Idade: ______",
                           "Tire uma foto e marque o @fast_grid!"]):
        ext = c.text_extents(l); c.move_to((W - ext[2]) / 2, H - 70 + i * 22); c.show_text(l)


def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    pdf = cairo.PDFSurface(f"{OUT}/moldes_capacete_fastgrid.pdf", *A4)
    c = cairo.Context(pdf)
    for t, s, p in PAGINAS:
        pagina(c, t, s, p); c.show_page()
    pdf.finish()
    for i, (t, s, p) in enumerate(PAGINAS, 1):
        sc = 2
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(A4[0] * sc), int(A4[1] * sc))
        c = cairo.Context(surf); c.scale(sc, sc)
        pagina(c, t, s, p)
        surf.write_to_png(f"{OUT}/molde_{i:02d}.png")


if __name__ == "__main__":
    main()
