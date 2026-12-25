"""Gera o terminal e os botões do perfil. Edite os textos abaixo e rode: python assets/gerar.py"""
import base64
import itertools
import math
import pathlib
import random
import re
import xml.dom.minidom
from xml.sax.saxutils import escape

AQUI = pathlib.Path(__file__).parent
MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"
# cores da foto de perfil: carvão, grafite e o branco da estrela
BG, TXT, FRACO, COR, RISCO = "#111110", "#e4e2dd", "#8d8b87", "#ffffff", "#77756f"

# ---- tesserato (o "quadrado 4D") em ASCII ----
COLS, ROWS, CW, LH = 62, 33, 5.4, 9.0
CORES = ("#4f4d49", "#7a7872", "#aeaca6")   # longe, meio, perto: só cinza
VERTICES = list(itertools.product((-1, 1), repeat=4))
ARESTAS = [(a, b) for a, b in itertools.combinations(VERTICES, 2) if sum(p != q for p, q in zip(a, b)) == 1]


def projeta(v, giro):
    """Gira no plano XW, inclina um pouco para dar para ver e projeta 4D -> 3D -> tela."""
    x, y, z, w = v
    x, w = x * math.cos(giro) - w * math.sin(giro), x * math.sin(giro) + w * math.cos(giro)
    k = 3 / (3 - w)                      # 4D -> 3D
    x, y, z = x * k, y * k, z * k
    x, z = x * math.cos(0.45) - z * math.sin(0.45), x * math.sin(0.45) + z * math.cos(0.45)
    y, z = y * math.cos(0.33) - z * math.sin(0.33), y * math.sin(0.33) + z * math.cos(0.33)
    k = 8 / (8 - z)                      # 3D -> tela
    return x * k, y * k, z


def quadro(giro):
    """Grade {(coluna, linha): (profundidade, caractere)} de um instante."""
    escala = 11.4
    tela = {}

    def celula(x, y):
        return (COLS - 1) / 2 + x * escala, (ROWS - 1) / 2 + y * escala * CW / LH

    def pinta(col, lin, prof, letra):
        col, lin = round(col), round(lin)
        if 0 <= col < COLS and 0 <= lin < ROWS and prof >= tela.get((col, lin), (-99, ""))[0]:
            tela[col, lin] = (prof, letra)

    pontos = {v: projeta(v, giro) for v in VERTICES}
    for a, b in ARESTAS:
        (x1, y1, z1), (x2, y2, z2) = pontos[a], pontos[b]
        (c1, l1), (c2, l2) = celula(x1, y1), celula(x2, y2)
        # um caractere por coluna (ou por linha): o traço sai fino, sem dobrar
        passos = max(1, round(max(abs(c2 - c1), abs(l2 - l1))))
        inclina = math.degrees(math.atan2(l2 - l1, c2 - c1)) % 180
        letra = "-" if inclina < 15 or inclina > 165 else "|" if 60 < inclina < 120 else "\\" if inclina < 90 else "/"
        for i in range(passos + 1):
            f = i / passos
            pinta(c1 + (c2 - c1) * f, l1 + (l2 - l1) * f, z1 + (z2 - z1) * f, letra)
    for x, y, z in pontos.values():
        pinta(*celula(x, y), z + 0.3, "@" if z > 0 else "o")
    return tela


def tesserato(x0, y0, quadros=48, seg=4.0):
    """Um quarto de volta em XW leva o tesserato nele mesmo, então o ciclo de pi/2 fecha sem emenda."""
    fatia = seg / quadros
    # anima mesmo com as animações do sistema desligadas (mesma escolha do portfólio)
    saida = f"<style>.f{{opacity:0;animation:f {seg}s step-end infinite}}@keyframes f{{0%{{opacity:1}}{100 / quadros:.4f}%,100%{{opacity:0}}}}</style>"
    for i in range(quadros):
        tela = quadro(i / quadros * math.pi / 2)
        camadas = ""
        for nivel, cor in enumerate(CORES):
            tsp = ""
            for lin in range(ROWS):
                linha = "".join(tela[c, lin][1] if (c, lin) in tela and (tela[c, lin][0] > -0.7) + (tela[c, lin][0] > 0.7) == nivel
                                else " " for c in range(COLS)).rstrip()
                corte = linha.lstrip()
                if corte:
                    tsp += (f'<tspan x="{x0 + (len(linha) - len(corte)) * CW:.1f}" y="{y0 + lin * LH:.1f}" '
                            f'textLength="{len(corte) * CW:.1f}">{escape(corte)}</tspan>')
            camadas += f'<text xml:space="preserve" fill="{cor}">{tsp}</text>'
        saida += f'<g class="f" style="animation-delay:-{(quadros - i) % quadros * fatia:.3f}s" font-size="9.5" font-weight="700">{camadas}</g>'
    return saida


def t(x, y, texto, cor=TXT, tam=14, peso=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{cor}" {extra}>{escape(texto)}</text>'


def digitando(x, y, frases, cw=8.4):
    """Escreve e apaga cada frase, letra por letra, com um _ piscando no fim."""
    passos, agora = [], 0.0  # (instante, frase, letras visíveis)
    for i, f in enumerate(frases):
        for n in range(len(f) + 1):
            passos.append((agora, i, n))
            agora += 0.08
        agora += 1.8
        for n in range(len(f) - 1, -1, -1):
            passos.append((agora, i, n))
            agora += 0.035
        agora += 0.4
    tempos = ";".join(f"{p[0] / agora:.5f}" for p in passos)

    def anima(atributo, valores):
        return (f'<animate attributeName="{atributo}" calcMode="discrete" dur="{agora:.2f}s" repeatCount="indefinite" '
                f'keyTimes="{tempos}" values="{";".join(valores)}"/>')

    saida = ""
    for i, f in enumerate(frases):
        larguras = [f"{n * cw:.0f}" if k == i else "0" for _, k, n in passos]
        saida += (f'<clipPath id="d{i}"><rect x="{x}" y="{y - 16}" width="0" height="22">{anima("width", larguras)}</rect></clipPath>'
                  + t(x, y, f, extra=f'clip-path="url(#d{i})" textLength="{len(f) * cw:.0f}" xml:space="preserve"'))
    cursor = [f"{x + n * cw + 1:.0f}" for _, _, n in passos]
    pisca = '<animate attributeName="opacity" calcMode="discrete" values="1;0" dur="1s" repeatCount="indefinite"/>'
    return saida + f'<text x="{x}" y="{y}" font-size="14" fill="{COR}">_{anima("x", cursor)}{pisca}</text>'


def salvar(nome, w, h, corpo):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'font-family="{MONO}">{corpo}</svg>')
    xml.dom.minidom.parseString(svg)  # falha aqui se o SVG sair quebrado
    (AQUI / f"{nome}.svg").write_text(svg, encoding="utf-8")


# ---- traço de desenho à mão ----
def risco(pontos, semente, treme=1.6):
    """Linha tremida: quebra cada trecho em pedaços curtos e desloca um pouco cada ponto."""
    r = random.Random(semente)
    d = ""
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(pontos, pontos[1:])):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 38))
        for k in range(n + 1):
            f = k / n
            d += f"{'M' if k == 0 else 'L'}{x1 + (x2 - x1) * f + r.uniform(-treme, treme):.1f} {y1 + (y2 - y1) * f + r.uniform(-treme, treme):.1f}"
    return d


def linha(d, cor=RISCO, esp=1.3, op=1):
    return f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{esp}" stroke-linecap="round" stroke-opacity="{op}"/>'


def ferve(desenho):
    """Três versões do mesmo desenho se revezando, como animação feita a lápis."""
    css = ("<style>.b{opacity:0;animation:b .6s step-end infinite}@keyframes b{0%{opacity:1}33.34%,100%{opacity:0}}</style>")
    return css + "".join(f'<g class="b" style="animation-delay:-{(3 - i) % 3 * 0.2:.1f}s">{desenho(i)}</g>' for i in range(3))


def moldura(w, h, semente):
    m = 4
    cantos = [(m, m), (w - m, m), (w - m, h - m), (m, h - m), (m, m)]
    return lambda i: linha(risco(cantos, semente + i), RISCO, 1.6) + linha(risco(cantos, semente + 50 + i, 2.6), RISCO, 0.8, 0.55)


def hachura(x, y, w, h, n, semente, op=0.3):
    """Riscos paralelos na diagonal, como o sombreado da foto."""
    r = random.Random(semente)
    d = ""
    for _ in range(n):
        px, py, c = x + r.uniform(0, w), y + r.uniform(0, h), r.uniform(8, 30)
        d += f"M{px:.1f} {py:.1f}l{c:.1f} {-c * r.uniform(0.6, 0.9):.1f}"
    return linha(d, RISCO, 0.8, op)


def estrela(cx, cy, raio, semente):
    """A estrela riscada da foto: pontas longas em cima e embaixo, outras menores e tortas."""
    r = random.Random(semente)
    pontas = [(-90, 1.0), (-38, 0.72), (4, 0.62), (48, 0.34), (90, 0.95), (150, 0.4), (183, 0.66), (228, 0.45)]
    pts = []
    for i, (ang, comp) in enumerate(pontas):
        prox = pontas[(i + 1) % len(pontas)][0] + (360 if i == len(pontas) - 1 else 0)
        for a, c in ((ang, comp), ((ang + prox) / 2, 0.14)):
            q = math.radians(a + r.uniform(-3, 3))
            c = raio * c * r.uniform(0.9, 1.1)
            pts.append(f"{cx + math.cos(q) * c:.1f},{cy + math.sin(q) * c:.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{COR}" stroke="{COR}" stroke-width="{raio / 30:.2f}" stroke-linejoin="round"/>'


def papel(w, h):
    return f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="{BG}"/>'


# ---- logos em branco e cinza, como a foto ----
def _dado(arquivo):
    return base64.b64encode((AQUI / "logos" / arquivo).read_bytes()).decode()


LETRARIO = re.search(r"<g fill=.*</g>", (AQUI / "logos" / "letrario.svg").read_text(encoding="utf-8"), re.S).group(0)
TRACO = f'fill="none" stroke="{TXT}" stroke-linecap="round" stroke-linejoin="round"'
# (viewBox, desenho)
LOGOS = {
    "noteeflow": ("12 9 40 48", f'<path d="M19 13h19l9 9v27a3 3 0 0 1-3 3H19a3 3 0 0 1-3-3V16a3 3 0 0 1 3-3z" fill="{TXT}"/>'
                  f'<path d="M38 13v7a2 2 0 0 0 2 2h7z" fill="{FRACO}"/><path d="M22 28h13" stroke="{FRACO}" stroke-width="3" stroke-linecap="round"/>'
                  f'<path d="M21 40c3.5-5 6.5-5 10 0s6.5 5 10 0" fill="none" stroke="{BG}" stroke-width="3.2" stroke-linecap="round"/>'),
    "letrario": ("0 0 120 120", LETRARIO.replace('fill="currentColor"', f'fill="{TXT}"')),
    "quasar": ("28 28 200 200", f'<ellipse cx="128" cy="128" rx="92" ry="36" fill="none" stroke="{TXT}" stroke-width="14" transform="rotate(-28 128 128)"/>'
               f'<circle cx="128" cy="128" r="34" fill="{TXT}"/>'),
    "lcstools": ("56 56 400 400", f'<g fill="none" stroke="{TXT}"><circle cx="256" cy="256" r="118" stroke-width="54"/>'
                 '<circle cx="256" cy="256" r="170" stroke-width="58" stroke-dasharray="60 73.5" transform="rotate(-10.1 256 256)"/></g>'
                 f'<path fill="{TXT}" d="M224 200h32v78h50v32h-82z"/>'),
    "ascii": ("0 0 40 40", f'<g {TRACO} stroke-width="3"><rect x="3" y="6" width="34" height="28" rx="3"/><path d="M10 15l6 5-6 5M20 27h10"/></g>'),
    "portfolio": ("0 0 40 40", f'<g {TRACO} stroke-width="2.8"><circle cx="20" cy="20" r="15"/><ellipse cx="20" cy="20" rx="7" ry="15"/><path d="M5 20h30"/></g>'),
    "linkedin": ("0 0 40 40", f'<rect x="3" y="3" width="34" height="34" rx="6" fill="{TXT}"/><g fill="{BG}"><circle cx="12" cy="12" r="3"/>'
                 '<path d="M9.500 17h5v14h-5zM17.500 17h4.8v2c1-1.500 2.800-2.400 4.700-2.400 3.600 0 5 2.300 5 5.900V31h-5v-7.5c0-1.700-.4-2.900-2.100-2.900s-2.400 1.300-2.4 3V31h-5z"/></g>'),
    "email": ("0 0 40 40", f'<g {TRACO} stroke-width="2.8"><rect x="4" y="9" width="32" height="23" rx="3"/><path d="M5 11l15 12 15-12"/></g>'),
}


def logo(nome, x, y, tam):
    if nome == "smartlcs":  # imagem: passa para cinza
        return ('<filter id="pb"><feColorMatrix type="saturate" values="0"/></filter>'
                f'<clipPath id="redondo"><circle cx="{x + tam / 2}" cy="{y + tam / 2}" r="{tam / 2}"/></clipPath>'
                f'<g clip-path="url(#redondo)"><image x="{x}" y="{y}" width="{tam}" height="{tam}" filter="url(#pb)" '
                f'href="data:image/webp;base64,{_dado("smartlcs.webp")}"/></g>')
    caixa_, desenho = LOGOS[nome]
    return f'<svg x="{x}" y="{y}" width="{tam}" height="{tam}" viewBox="{caixa_}">{desenho}</svg>'


# ---- terminal ----
c = papel(880, 372)
c += hachura(8, 270, 130, 90, 70, 1) + hachura(720, 48, 130, 70, 60, 2) + hachura(800, 280, 40, 80, 30, 3, 0.2)
c += ferve(lambda i: moldura(880, 372, 10)(i) + linha(risco([(8, 40), (872, 40)], 70 + i, 1.2)) + estrela(26, 22, 13, 80 + i))
c += t(440, 27, "lucas@smartlcs: ~", FRACO, 12, extra='text-anchor="middle"')
c += tesserato(26, 64)
c += ferve(lambda i: estrela(820, 92, 34, 90 + i))   # a estrela da foto
x = 388
c += f'<text x="{x}" y="80" font-size="14" font-weight="700" fill="{COR}">lucas<tspan fill="{FRACO}">@</tspan>smartlcs</text>'
c += ferve(lambda i: linha(risco([(x, 93), (x + 122, 93)], 30 + i, 1.1), RISCO, 1.4))
for i, (rotulo, valor) in enumerate([("nome", "Lucas Silva"), ("empresa", "SmartLCS (fundador)"), ("curso", "Engenharia de Software"),
                                     ("local", "São Paulo, Brasil"), ("linguagens", "Python, JavaScript, TypeScript"),
                                     ("uso", "React, Vite, FastAPI"), ("sistema", "Windows e Linux"), ("editor", "VS Code e Vim")]):
    c += t(x, 122 + i * 23, rotulo + ":", FRACO, peso=700) + t(x + 104, 122 + i * 23, valor)
c += t(x, 334, "$ faço", FRACO) + digitando(x + 60, 334, ["sites para empresas", "apps que abrem sem internet", "automação com IA", "ferramentas em Python"])
salvar("terminal", 880, 372, c)

# ---- botões de projeto ----
for k, (nome, titulo, frase) in enumerate([
        ("noteeflow", "NoteeFlow", "notas que abrem sem internet"),
        ("letrario", "Letrário", "fonética e latim para Letras"),
        ("ascii", "ASCII Player", "vídeo dentro do terminal"),
        ("lcstools", "LCS Tools", "texto, datas, contas e sorteio"),
        ("smartlcs", "SmartLCS", "o site da minha empresa"),
        ("quasar", "Quasar Hub", "meus vídeos, agendados")]):
    c = papel(412, 74) + hachura(344, 40, 44, 28, 14, k + 4) + ferve(lambda i: moldura(412, 74, 100 + k * 9)(i))
    c += logo(nome, 18, 18, 38) + t(70, 33, titulo, TXT, 16, 700) + t(70, 55, frase, FRACO, 13)
    if nome == "quasar":
        c += t(392, 33, "privado", FRACO, 12, extra='text-anchor="end"')
    else:
        c += ferve(lambda i: estrela(384, 28, 13, 200 + k * 9 + i))
    salvar(f"p-{nome}", 412, 74, c)

# ---- botões de contato ----
for k, (nome, texto) in enumerate([("portfolio", "portfólio"), ("linkedin", "linkedin"), ("email", "e-mail")]):
    c = papel(270, 48) + hachura(8, 18, 40, 24, 14, k + 40) + ferve(lambda i: moldura(270, 48, 300 + k * 9)(i))
    c += logo(nome, 62, 13, 22) + t(146, 29, texto, TXT, 15, 700, 'text-anchor="middle"')
    salvar(f"b-{nome}", 270, 48, c)

# ---- títulos: fundo transparente, para funcionar no tema claro também ----
for k, nome in enumerate(["projetos", "contato"]):
    larg = 20 + len(nome) * 12
    salvar(f"s-{nome}", 880, 46, t(14, 28, nome, FRACO, 20, 700)
           + ferve(lambda i: linha(risco([(8, 38), (larg + 18, 36)], 400 + k * 9 + i, 1.3), FRACO, 2.2)
                             + linha(risco([(larg + 30, 24), (872, 24)], 450 + k * 9 + i, 1.2), FRACO, 0.9, 0.5)
                             + estrela(larg + 22, 22, 11, 470 + k * 9 + i).replace(COR, FRACO)))

print("ok")
