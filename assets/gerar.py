"""Gera os SVGs do perfil. Edite os textos abaixo e rode: python assets/gerar.py"""
import base64
import math
import pathlib
import textwrap
import xml.dom.minidom
from xml.sax.saxutils import escape

AQUI = pathlib.Path(__file__).parent
BG, LINHA, TXT, FRACO, CIANO, VERDE = "#020617", "#1e293b", "#f1f5f9", "#a3b2c7", "#22d3ee", "#34d399"
MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"
SANS = "-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif"


def t(x, y, texto, tam=14, cor=TXT, fonte=MONO, peso=400, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{fonte}" font-size="{tam}" font-weight="{peso}" fill="{cor}" {extra}>{escape(texto)}</text>'


def logo(x, y, lado, arquivo, extra=""):
    """Embute a imagem no SVG: o GitHub não deixa um SVG carregar arquivo de fora."""
    f = AQUI / "logos" / arquivo
    tipo = "svg+xml" if f.suffix == ".svg" else f.suffix[1:]
    dados = base64.b64encode(f.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{lado}" height="{lado}" href="data:image/{tipo};base64,{dados}" {extra}/>'


def janela(w, h, titulo):
    return (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="{BG}" stroke="{LINHA}"/>'
            f'<circle cx="24" cy="23" r="6" fill="#f87171"/><circle cx="44" cy="23" r="6" fill="#fbbf24"/><circle cx="64" cy="23" r="6" fill="{VERDE}"/>'
            + t(w / 2, 28, titulo, 12, FRACO, extra='text-anchor="middle"') + f'<path d="M1 45H{w-1}" stroke="{LINHA}"/>')


def aparece(conteudo, quando):
    return f'<g opacity="0">{conteudo}<animate attributeName="opacity" from="0" to="1" begin="{quando}s" dur="0.3s" fill="freeze"/></g>'


def salvar(nome, w, h, corpo):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{corpo}</svg>'
    xml.dom.minidom.parseString(svg)  # falha aqui se o SVG sair quebrado
    (AQUI / f"{nome}.svg").write_text(svg, encoding="utf-8")


def comando(y, texto):
    return t(32, y, "lucas@smartlcs", 14, VERDE, peso=700) + t(148, y, ":~$", 14, CIANO) + t(184, y, texto, 14)


# mandala ASCII do project-mind (js/hero.js), versão pequena: menos camadas para não virar ruído
def mandala(p, cols, rows, a_):
    R = min(cols / 2, rows / 2 * a_) * 0.98
    linhas = []
    for y in range(rows):
        s = ""
        for x in range(cols):
            dx, dy = x - cols / 2, (y - rows / 2) * a_
            d = math.hypot(dx, dy) / R
            if d > 1.02:
                s += " "
                continue
            a = math.atan2(dy, dx)
            v = 0.0
            if abs(d - 1) < 0.018 or abs(d - 0.6) < 0.015: v += 1.6                                  # círculos
            if d > 0.45 and abs(math.cos(4 * (a + p * math.pi / 2)) * d - 0.72) < 0.028: v += 1.3    # estrela de 8
            if 0.6 < d < 0.96 and abs(math.sin(8 * (a - p * math.pi / 8))) < 0.05: v += 0.7          # raios
            s += " .:-=+*#%@"[min(9, int(v * 4 + 0.5))]
        linhas.append(s.rstrip())
    return linhas


def mandala_svg(cx, cy, quadros=24, seg=6, cols=62, rows=36, cw=3.0, lh=5.2):
    x0, y0 = cx - cols * cw / 2, cy - rows * lh / 2
    fatia = seg / quadros
    # anima mesmo com as animações do sistema desligadas (mesma escolha do portfólio); é um giro lento, sem piscar
    saida = f"<style>.f{{opacity:0;animation:f {seg}s step-end infinite}}@keyframes f{{0%{{opacity:1}}{100/quadros:.4f}%,100%{{opacity:0}}}}</style>"
    for i in range(quadros):
        tsp = ""
        for j, linha in enumerate(mandala(i / quadros, cols, rows, lh / cw)):
            corte = linha.lstrip()
            if corte:
                tsp += f'<tspan x="{x0 + (len(linha) - len(corte)) * cw:.1f}" y="{y0 + j * lh:.1f}" textLength="{len(corte) * cw:.1f}">{escape(corte)}</tspan>'
        saida += (f'<text class="f" style="animation-delay:-{(quadros - i) % quadros * fatia:.2f}s" xml:space="preserve" '
                  f'font-family="{MONO}" font-size="5" font-weight="700" fill="{CIANO}" fill-opacity="0.75">{tsp}</text>')
    return saida


def prompt(y, texto):
    return t(32, y, "$", 15, VERDE, peso=700) + t(52, y, texto, 15, FRACO)


def digitando(x, y, frases, cw=9.0, tam=15):
    """Escreve e apaga cada frase, letra por letra, com um _ piscando no fim. Repete para sempre."""
    passos, agora = [], 0.0  # (instante, frase, letras visíveis)
    for i, f in enumerate(frases):
        for n in range(len(f) + 1):
            passos.append((agora, i, n))
            agora += 0.07
        agora += 1.8
        for n in range(len(f) - 1, -1, -1):
            passos.append((agora, i, n))
            agora += 0.03
        agora += 0.35
    tempos = ";".join(f"{p[0] / agora:.5f}" for p in passos)

    def anima(atributo, valores):
        return (f'<animate attributeName="{atributo}" calcMode="discrete" dur="{agora:.2f}s" repeatCount="indefinite" '
                f'keyTimes="{tempos}" values="{";".join(valores)}"/>')

    saida = ""
    for i, f in enumerate(frases):
        larguras = [f"{n * cw:.0f}" if k == i else "0" for _, k, n in passos]
        saida += (f'<clipPath id="d{i}"><rect x="{x}" y="{y - 18}" width="0" height="26">{anima("width", larguras)}</rect></clipPath>'
                  + t(x, y, f, tam, "#7dd3fc", peso=700, extra=f'clip-path="url(#d{i})" textLength="{len(f) * cw:.0f}" xml:space="preserve"'))
    cursor = [f"{x + n * cw + 2:.0f}" for _, _, n in passos]
    pisca = '<animate attributeName="opacity" calcMode="discrete" values="1;0" dur="0.9s" repeatCount="indefinite"/>'
    return saida + f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{tam}" font-weight="700" fill="{CIANO}">_{anima("x", cursor)}{pisca}</text>'


# terminal principal
c = janela(880, 290, "lucas@smartlcs: ~")
c += mandala_svg(730, 172)
c += '<clipPath id="r"><circle cx="730" cy="170" r="30"/></clipPath>' + logo(700, 140, 60, "smartlcs.webp", 'clip-path="url(#r)"')
c += prompt(80, "whoami")
c += t(32, 122, "Lucas Silva", 36, TXT, SANS, 800) + t(32, 150, "Fundador da SmartLCS · Engenharia de Software", 16, CIANO, SANS, 600)
c += prompt(200, "eu construo")
c += digitando(160, 200, ["sites para empresas", "sistemas web que funcionam offline", "automações com IA", "ferramentas em Python"])
c += t(32, 254, "✓ aberto a projetos e oportunidades", 14, VERDE)
salvar("header", 880, 290, c)


# ---- ícones: uma grade de 48x48, traço ciano da mesma espessura e um único detalhe verde em cada um ----
def verde(d):
    return f'<path d="{d}" stroke="{VERDE}"/>'


def icone(x, y, lado, desenho, cor=CIANO, traco=2):
    """traco é a espessura final em px, igual em qualquer tamanho de ícone."""
    e = lado / 48
    return (f'<g transform="translate({x:.2f} {y:.2f}) scale({e:.4f})" fill="none" stroke="{cor}" stroke-width="{traco / e:.3f}" '
            f'stroke-linecap="round" stroke-linejoin="round">{desenho}</g>')


def barra(i, h, cor):
    d = lambda a: f"M{4.5 + i * 6.5} {24 - a / 2}v{a}"
    return (f'<path d="{d(h)}" stroke="{cor}"><animate attributeName="d" values="{d(h)};{d(h * 0.5)};{d(h)}" dur="2.4s" '
            f'begin="-{i * 0.3:.1f}s" repeatCount="indefinite"/></path>')


NOTA = '<path d="M28 5H13a4 4 0 0 0-4 4v30a4 4 0 0 0 4 4h22a4 4 0 0 0 4-4V16z M28 5v11h11"/>' + verde("M16 31c3-5 5.5-5 8 0s5 5 8 0")    # logo do NoteeFlow
QUASAR = f'<ellipse cx="24" cy="24" rx="21" ry="10" transform="rotate(-28 24 24)"/><circle cx="24" cy="24" r="8.5" fill="{VERDE}" stroke="{BG}"/>'    # logo do Quasar
ONDAS = "".join(barra(i, h, VERDE if i == 3 else CIANO) for i, h in enumerate([8, 20, 30, 40, 30, 20, 8]))
PLAYER = '<rect x="4" y="7" width="40" height="34" rx="4"/><path d="M4 16h40"/>' + verde("M20 22.500v12l10-6z")
LCS = ('<path d="M21.5 4.500a5 5 0 0 1 5 0l13 7.500a5 5 0 0 1 2.5 4.300v15.400a5 5 0 0 1-2.5 4.300l-13 7.500a5 5 0 0 1-5 0l-13-7.500A5 5 0 0 1 6 31.700V16.300A5 5 0 0 1 8.5 12z"/>'
       + verde("M6 21l14.3 8.2 M42 27l-14.3-8.2") + f'<g stroke="{VERDE}"><circle cx="24" cy="16.7" r="4.2"/><circle cx="24" cy="31.3" r="4.2"/></g>')    # logo da SmartLCS
CAIXA = '<rect x="4" y="15" width="40" height="26" rx="4"/><path d="M16 15v-4a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v4 M4 26h15 M29 26h15"/>' + verde("M19 23h10v7H19z")
GLOBO = '<circle cx="24" cy="24" r="19"/><path d="M24 5c-11 11-11 27 0 38c11-11 11-27 0-38z"/>' + verde("M5 24h38")
LINKEDIN = '<rect x="5" y="5" width="38" height="38" rx="5"/><path d="M15.5 22v12 M23.5 22v12 M23.5 27.500c0-7.5 10-7.5 10 0V34"/>' + verde("M15.5 14.500v.01")
CARTA = '<rect x="4" y="9" width="40" height="30" rx="4"/>' + verde("M5.5 13L24 27l18.5-14")
SETA = '<path d="M12 36L36 12 M17 12h19v19"/>'
CADEADO = '<rect x="9" y="21" width="30" height="21" rx="4"/><path d="M15 21v-6a9 9 0 0 1 18 0v6"/>'


# ---- painéis: a mesma janela do topo; os do celular (-m) são mais altos e estreitos para o texto não encolher ----
def painel(nome, i, n, larg, alt, corpo, divisa, vao):
    """Painel i de uma fila de n. O vão fica dentro do SVG (o GitHub já soma uns px na vertical), e as pontas da fila alinham com o terminal do topo."""
    w = larg / n
    esq, dir_ = vao * i / n, w - vao * (n - 1 - i) / n
    c = (f'<rect x="{esq + 1:.2f}" y="1" width="{dir_ - esq - 2:.2f}" height="{alt - 2}" rx="12" fill="{BG}" stroke="{LINHA}"/>')
    c += f'<path d="M{esq + divisa:.2f} 1V{alt - 1}" stroke="{LINHA}"/>' if divisa else ""
    salvar(nome, round(w, 2), alt + vao - 2, c + corpo(esq, dir_))


for k, (nome, desenho, titulo, frase, link) in enumerate([
        ("noteeflow", NOTA, "NoteeFlow", "Notas privadas e offline", True),
        ("quasar", QUASAR, "Quasar Hub", "Automação de vídeos · privado", False),
        ("voxgeen", ONDAS, "VoxGeen AI", "Texto vira narração com IA", True),
        ("ascii", PLAYER, "ASCII Player", "Vídeo dentro do terminal", True),
        ("smartlcs", LCS, "SmartLCS", "O site da minha empresa", True),
        ("lcstools", CAIXA, "LCS Tools", "Caixa de ferramentas web", True)]):
    canto = lambda x, y, lado: icone(x, y, lado, SETA if link else CADEADO, CIANO if link else FRACO, 1.8)
    painel(f"p-{nome}", k % 2, 2, 880, 88, lambda e, d: icone(e + 23, 23, 42, desenho) + t(e + 108, 40, titulo, 19, TXT, SANS, 700)
           + t(e + 108, 63, frase, 13, FRACO) + canto(d - 38, 36, 16), 88, 12)
    linhas = [s for parte in frase.split(" · ") for s in textwrap.wrap(parte, 20)]
    painel(f"p-{nome}-m", k % 2, 2, 360, 128, lambda e, d: icone(e + 14, 14, 34, desenho) + t(e + 14, 76, titulo, 17, TXT, SANS, 700)
           + "".join(t(e + 14, 96 + j * 17, s, 12, FRACO) for j, s in enumerate(linhas)) + canto(d - 29, 15, 14), 0, 8)

for k, (nome, desenho, titulo, sub) in enumerate([
        ("portfolio", GLOBO, "Portfólio", "smartlcs.netlify.app"),
        ("linkedin", LINKEDIN, "LinkedIn", "in/lucassilva369"),
        ("email", CARTA, "E-mail", "fale comigo")]):
    painel(f"b-{nome}", k, 3, 880, 64, lambda e, d: icone(e + 18, 18, 28, desenho) + t(e + 80, 29, titulo, 16, TXT, SANS, 700)
           + t(e + 80, 47, sub, 12, FRACO) + icone(d - 30, 25, 14, SETA, traco=1.8), 64, 12)
    painel(f"b-{nome}-m", k, 3, 360, 76, lambda e, d: icone((e + d) / 2 - 13, 14, 26, desenho)
           + t(f"{(e + d) / 2:.2f}", 60, titulo, 14, TXT, SANS, 700, 'text-anchor="middle"'), 0, 8)

print("ok")
