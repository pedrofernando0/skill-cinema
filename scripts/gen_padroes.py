#!/usr/bin/env python3
"""Gera padroes de calibracao em YUV 10-bit bt709 range limitado (64..940).

Autoria direta em YUV: nao ha conversao RGB->YUV no caminho, entao o valor que
o padrao pede e exatamente o valor que sai no arquivo. Mesma cadeia de vídeo 10-bit do setup.

Reescrito em 01/09/2026 (revisao adversarial pedida pelo usuario, depois de a
primeira reescrita do texto ter ficado com instrucoes erradas):
  - o bloco de instrucao agora fica no canto SUPERIOR DIREITO (o menu da TV
    ocupa a esquerda);
  - cada texto descreve primeiro o que se VE, depois o que fazer;
  - etiquetas com os valores de referencia aparecem no proprio padrao;
  - a explicacao das barras abaixo do preto (invisiveis nesta cadeia) substitui
    a antiga frase sobre "quatro barras", que nao conferia com a tela;
  - VALORES E GEOMETRIA DOS PADROES NAO MUDARAM — so o texto composto no plano
    Y, fora das regioes de medicacao (unica excecao: 05, avisa na tela).

O texto e composto direto no plano Y (cinza 700; no campo cinza do 07 o texto
e escuro, para nao parecer mancha), croma neutra.
"""
import numpy as np, os, subprocess, sys, tempfile

W, H = 3840, 2160
BLACK, WHITE = 64, 940          # 10-bit, range limitado
IRE = (WHITE - BLACK) / 100.0   # 8.76 codigos por IRE
NEUTRAL = 512
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def novo():
    y = np.full((H, W), BLACK, dtype=np.uint16)
    u = np.full((H // 2, W // 2), NEUTRAL, dtype=np.uint16)
    v = np.full((H // 2, W // 2), NEUTRAL, dtype=np.uint16)
    return y, u, v


def rgb2ycbcr(r, g, b):
    """R',G',B' em 0..1 -> Y,Cb,Cr 10-bit limitado, Rec.709."""
    yl = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Y = 64 + 876 * yl
    Cb = 512 + 896 * (b - yl) / 1.8556
    Cr = 512 + 896 * (r - yl) / 1.5748
    return int(round(Y)), int(round(Cb)), int(round(Cr))


def caixa(y, x0, y0, x1, y1, val):
    y[y0:y1, x0:x1] = val


def caixa_cor(planos, x0, y0, x1, y1, rgb):
    y, u, v = planos
    Y, Cb, Cr = rgb2ycbcr(*rgb)
    y[y0:y1, x0:x1] = Y
    u[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = Cb
    v[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = Cr


def _mascara(texto, fs, sp, dx, dy):
    """Renderiza texto em branco sobre preto e devolve a mascara booleana."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                     encoding="utf-8") as tf:
        tf.write(texto)
        tmp = tf.name
    try:
        r = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
             "-i", f"color=c=black:s={W}x{H}:d=1",
             "-vf", (f"drawtext=fontfile={FONTE}:textfile={tmp}:"
                     f"fontcolor=white:fontsize={fs}:line_spacing={sp}:"
                     f"x={dx}:y={dy}"),
            "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            capture_output=True, check=True)
    finally:
        os.unlink(tmp)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W) > 100


def instrucao(planos, texto, fs=48, y0=26, val=700):
    """Bloco ancorado no canto SUPERIOR DIREITO (motivo: o menu da TV fica na
    esquerda e cobriria o texto)."""
    m = _mascara(texto, fs, fs // 5, "main_w-text_w-80", y0)
    planos[0][m] = val


def etiqueta(planos, texto, cx, y, fs=40, val=700):
    """Etiqueta curta centralizada horizontalmente em cx — referencia visual
    queimada junto do elemento que ela nomeia."""
    w_est = int(len(texto) * fs * 0.62)
    m = _mascara(texto, fs, 6, max(0, cx - w_est // 2), y)
    planos[0][m] = val


def salvar(nome, planos):
    y, u, v = planos
    p = os.path.join(OUT, nome + ".raw")
    with open(p, "wb") as f:
        f.write(np.clip(y, 0, 1023).astype("<u2").tobytes())
        f.write(np.clip(u, 0, 1023).astype("<u2").tobytes())
        f.write(np.clip(v, 0, 1023).astype("<u2").tobytes())
    print(nome, "->", p)


# ---------------------------------------------------------------- 01 PLUGE
# Fundo no preto de video (64). Barras a -4, -2, +2, +4 IRE.
# As duas negativas ficam abaixo do preto de video: nesta cadeia (mpv -> GPU
# -> HDMI limitado) elas sao cortadas e NUNCA aparecem na TV. O texto na tela
# diz isso; a etiqueta +2 marca a barra-guia do ajuste.
p = novo()
niveis = [(-4, "-4"), (-2, "-2"), (2, "+2"), (4, "+4")]
bw, bh = 380, 900
x = (W - (len(niveis) * bw + (len(niveis) - 1) * 60)) // 2
centros = []
for ire, _ in niveis:
    val = int(round(BLACK + ire * IRE))
    caixa(p[0], x, 600, x + bw, 600 + bh, val)
    centros.append(x + bw // 2)
    x += bw + 60
instrucao(p, "01 — BRILHO da TV — define o ponto do preto (menu Imagem)\n"
             "Você vê: fundo preto com duas barras mais claras no centro\n"
             "(etiquetas embaixo: +2 guia o ajuste; +4 é apoio).\n"
             "Existem outras duas barras no arquivo, ABAIXO do preto: nada\n"
             "abaixo do preto chega a esta TV, então elas nunca aparecem —\n"
             "isso é normal e faz parte do teste.\n"
             "Faça: baixe o Brilho até as duas barras sumirem no fundo;\n"
             "depois suba devagar até a barra +2 reaparecer de leve, como\n"
             "um fantasma, e pare aí. Preto lavado = Brilho alto demais;\n"
             "sombra morta = baixo demais. 'Luz de fundo' não se mexe aqui.")
etiqueta(p, "+2", centros[2], 1520)
etiqueta(p, "+4", centros[3], 1520)
salvar("01-pluge", p)

# ------------------------------------------------------- 02 clipping branco
# Degraus perto do branco de referencia (940 = 100 IRE).
# Acima de 100 IRE (super-branco) e esperado fundir: o teste e distinguir
# 95/98/100. Cada bloco sai etiquetado com o proprio valor.
p = novo()
degraus = [90, 95, 98, 100, 102, 105, 109]
bw = 460
x = (W - (len(degraus) * bw + (len(degraus) - 1) * 20)) // 2
for ire in degraus:
    caixa(p[0], x, 600, x + bw, 1500, int(round(BLACK + ire * IRE)))
    etiqueta(p, str(ire), x + bw // 2, 1520)
    x += bw + 20
instrucao(p, "02 — CONTRASTE da TV — define o ponto do branco (menu Imagem)\n"
             "Você vê: sete blocos quase brancos, etiquetados embaixo\n"
             "(90, 95, 98, 100, 102, 105, 109).\n"
             "Os três últimos (102, 105, 109) estão ACIMA do branco de\n"
             "referência: virarem um tom só é o comportamento correto.\n"
             "Faça: suba o Contraste até os blocos 95, 98 e 100 se fundirem\n"
             "num branco só; depois baixe devagar até distinguir de novo\n"
             "esses três, em degraus claros. Pare aí.")
salvar("02-branco", p)

# ------------------------------------------------------------- 03 rampa
# Rampa continua 0->100 IRE em cima, escada de 20 degraus embaixo.
# Revela banding, gamma travado e crushing nas pontas. Os dois primeiros
# degraus somem no preto por natureza (ficam no/abaixo do ponto de preto).
p = novo()
rampa = np.linspace(BLACK, WHITE, W).astype(np.uint16)
p[0][300:1100, :] = rampa[None, :]
n = 20
for i in range(n):
    val = int(round(BLACK + (WHITE - BLACK) * i / (n - 1)))
    caixa(p[0], i * W // n, 1300, (i + 1) * W // n, 1900, val)
instrucao(p, "03 — GAMMA da TV — o meio da escala (preto e branco já ajustados)\n"
             "Você vê: em cima, rampa lisa do preto ao branco; embaixo, uma\n"
             "escada de 20 degraus de cinza. Os dois primeiros degraus somem\n"
             "no preto — é normal (estão no ponto de preto ou abaixo dele).")
instrucao(p, "Faça: escolha o gamma em que nenhum par de degraus vira um só e\n"
             "a rampa não mostre faixas. Sala escura: 2.4 (ou a opção mais escura).",
          fs=44, y0=1940)
salvar("03-rampa", p)

# ------------------------------------------------- 04 barras de cor 75% 709
# Sete barras 75% Rec.709 + faixa preto/branco 100%/preto embaixo
# (referencia de saturacao). Texto curto: so sobra faixa livre acima de y=200.
p = novo()
bars = [(.75, .75, .75), (.75, .75, 0), (0, .75, .75), (0, .75, 0),
        (.75, 0, .75), (.75, 0, 0), (0, 0, .75)]
bw = W // len(bars)
for i, rgb in enumerate(bars):
    caixa_cor(p, i * bw, 200, (i + 1) * bw, 1500, rgb)
# faixa inferior: preto / branco 100% / preto, para referencia de saturacao
caixa_cor(p, 0, 1500, W // 3, 2000, (0, 0, 0))
caixa_cor(p, W // 3, 1500, 2 * W // 3, 2000, (1, 1, 1))
caixa_cor(p, 2 * W // 3, 1500, W, 2000, (0, 0, 0))
instrucao(p, "04 — COR (saturação) e TINTA (matiz), menu Imagem: os dois no meio (50)\n"
             "Você vê: sete barras coloridas; embaixo delas, faixa preto/branco/preto.\n"
             "Cor acima de 50 faz as cores berrarem; abaixo, ficam sem graça. Tinta\n"
             "empurra tudo para o verde ou para o roxo. Temperatura de cor: Quente.",
          fs=40, y0=4)
salvar("04-barras", p)

# ------------------------------------------------------- 05 geometria/overscan
# Duas molduras (borda extrema e 1% para dentro) e grade. A guia e a moldura
# da borda extrema: overscan come ela primeiro. O texto comeca ABAIXO das
# duas molduras (y0=48) para nao cortar linha nenhuma delas; corta parte da
# grade, e isso esta dito na propria tela.
p = novo()
p[0][:, :] = BLACK
m = 4
p[0][0:m, :] = WHITE; p[0][H - m:H, :] = WHITE
p[0][:, 0:m] = WHITE; p[0][:, W - m:W] = WHITE
o = int(W * 0.01)
p[0][o:o + m, o:W - o] = WHITE; p[0][H - o - m:H - o, o:W - o] = WHITE
p[0][o:H - o, o:o + m] = WHITE; p[0][o:H - o, W - o - m:W - o] = WHITE
for i in range(1, 12):
    xx = i * W // 12
    p[0][:, xx:xx + 2] = 500
for i in range(1, 8):
    yy = i * H // 8
    p[0][yy:yy + 2, :] = 500
instrucao(p, "05 — TAMANHO DA IMAGEM: a TV não pode cortar a borda da tela\n"
             "Você vê: duas molduras brancas finas (uma colada na borda da tela,\n"
             "outra um pouco para dentro) e uma grade. A guia é a moldura da\n"
             "borda: ela tem de aparecer INTEIRA nos 4 lados. Se faltar em algum:\n"
             "menu da TV — Ajuste de tela / Formato — Original / Just Scan /\n"
             "Ponto a Ponto / 1:1. (Este texto passa sobre parte da grade de\n"
             "propósito: é a instrução, não um corte da TV.)",
          fs=42, y0=48)
salvar("05-geometria", p)

# ------------------------------------------------------------- 06 nitidez
# Grade de 1px em cima; sete blocos de barras com periodo crescente embaixo,
# cada bloco etiquetado com a largura da linha em pixels. Com nitidez ligada
# aparece halo claro nas bordas. Baixe ate sumir o halo; se o zero borrar,
# use o neutro (50).
p = novo()
for i in range(0, W, 2):
    p[0][300:1000, i:i + 1] = WHITE
for i in range(300, 1000, 2):
    p[0][i:i + 1, :] = WHITE
# blocos de barras com periodo crescente
x = 100
for per in (2, 3, 4, 6, 8, 12, 16):
    for k in range(x, x + 460, per):
        p[0][1200:1900, k:k + per // 2 or 1] = WHITE
    etiqueta(p, str(per), x + 230, 1920)
    x += 520
instrucao(p, "06 — NITIDEZ da TV (menu Imagem; desligue também 'realce de borda')\n"
             "Você vê: grade finíssima em cima; embaixo, sete grupos de linhas\n"
             "cada vez mais grossas (o número é a largura da linha, em pixels).\n"
             "Baixe a Nitidez até sumir o halo branco em torno das linhas e da\n"
             "grade. Se no zero tudo borrar, suba até o neutro (50).")
salvar("06-nitidez", p)

# ----------------------------------------------------- 07 campo cinza 50 IRE
# Campo uniforme para diagnosticar o painel. Texto ESCURO de proposito: sobre
# o cinza 500, texto claro pareceria mancha — e mancha e justamente o que se
# procura aqui.
p = novo()
p[0][:, :] = int(round(BLACK + 50 * IRE))
instrucao(p, "07 — UNIFORMIDADE DO PAINEL — não há ajuste aqui; é só olhar\n"
             "A tela inteira deve ser um cinza só, sem variação.\n"
             "Manchas, faixas ou cantos mais claros ou mais escuros são do\n"
             "painel: nenhuma regulagem da TV conserta. Anote o que vir.\n"
             "(Ignore este texto escuro no canto — é a instrução do teste.)",
          val=200)
salvar("07-cinza50", p)

# ------------------------------------------------------------ 08 preto total
p = novo()
instrucao(p, "08 — PRETO — conferência final, com a sala às escuras\n"
             "Você vê: tela inteira preta.\n"
             "O preto deve parecer fundo, não um cinza que brilha.\n"
             "Se parecer cinza: rode 'calibrar 1' no terminal e baixe um\n"
             "pouco o Brilho no padrão 1.\n"
             "Se a luz vazar perto das bordas ou a tela pulsar: desligue o\n"
             "'contraste dinâmico' e, se a TV tiver, o 'local dimming'\n"
             "(escurecimento local). Persistindo o vazamento, é do painel.")
salvar("08-preto", p)
