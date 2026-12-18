"""Gera a logo do Painel da Mídia (IgrejaKit) e todos os ícones a partir dela.

A logo é o "selo do telão": aro de ouro com contas, campo azul com raios, estrelas
e granulado, e um telão dourado que mostra a letra (Holyrics) e o selo de gravação ao vivo (OBS),
par do selo da Arca do IgrejaKit.

    python packaging/marca/gerar_marca.py

Precisa do Pillow e do Google Chrome (ou Edge) instalados: o navegador desenha o
SVG (texturas e filtros) e o Pillow reduz e monta o .ico. Escreve:

    packaging/marca/logo.svg, logo-pequeno.svg   fontes
    packaging/marca/previa.png                   logo em 1024 px
    app/static/icons/*.png, favicon.ico          painel web e PWA
    launcher/icone*.png                          janela e bandeja do launcher
    packaging/icone.ico                          exe e instalador
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
ICONES = RAIZ / "app" / "static" / "icons"

C = 512  # centro do desenho de 1024


def _estrela(x: float, y: float, r: float) -> str:
    """Estrela de quatro pontas com lados curvos."""
    k = r * 0.18
    return (
        f"M{x},{y - r} Q{x + k},{y - k} {x + r},{y} Q{x + k},{y + k} {x},{y + r} "
        f"Q{x - k},{y + k} {x - r},{y} Q{x - k},{y - k} {x},{y - r}Z"
    )


def _raios(cx: float, cy: float, comprimento: float, n: int) -> str:
    partes = []
    for i in range(n):
        a = 2 * math.pi * i / n
        largura = (math.pi / n) * (0.55 if i % 2 else 0.9)
        x1 = cx + comprimento * math.cos(a - largura / 2)
        y1 = cy + comprimento * math.sin(a - largura / 2)
        x2 = cx + comprimento * math.cos(a + largura / 2)
        y2 = cy + comprimento * math.sin(a + largura / 2)
        partes.append(f"M{cx},{cy} L{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}Z")
    return " ".join(partes)


def _contas(r: float, n: int, raio: float) -> str:
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = C + r * math.cos(a), C + r * math.sin(a)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{raio}" fill="url(#conta)"/>')
    return "".join(out)


def logo_detalhada() -> str:
    estrelas = [
        (176, 336, 22), (848, 336, 18), (330, 196, 14), (688, 178, 18),
        (186, 470, 12), (846, 456, 16), (262, 760, 10), (770, 748, 12),
        (412, 150, 8), (612, 132, 9), (150, 380, 7), (884, 360, 8),
    ]
    pontos = [
        (300, 260, 3), (720, 250, 3.5), (210, 560, 2.5), (820, 600, 3),
        (360, 250, 2), (650, 230, 2.5), (560, 170, 2), (460, 196, 2.5),
        (180, 640, 2), (860, 660, 2), (300, 820, 2.5), (720, 830, 2),
    ]
    estrelas_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="{r * 1.6}" fill="url(#brilho)"/>'
        f'<path d="{_estrela(x, y, r)}" fill="#FFF4CC"/>'
        for x, y, r in estrelas
    )
    pontos_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FFF0C0" opacity=".85"/>' for x, y, r in pontos
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
<defs>
  <linearGradient id="ouro" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FFF3C9"/><stop offset=".16" stop-color="#EDC970"/>
    <stop offset=".36" stop-color="#B07E22"/><stop offset=".5" stop-color="#F8DE92"/>
    <stop offset=".66" stop-color="#A3711C"/><stop offset=".84" stop-color="#E6BB58"/>
    <stop offset="1" stop-color="#7A5512"/>
  </linearGradient>
  <linearGradient id="ouroInv" href="#ouro" x1="1" y1="1" x2="0" y2="0"/>
  <linearGradient id="ouroV" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFF1C2"/><stop offset=".25" stop-color="#E8BF5E"/>
    <stop offset=".6" stop-color="#A8761F"/><stop offset=".85" stop-color="#D9A940"/>
    <stop offset="1" stop-color="#8A6418"/>
  </linearGradient>
  <linearGradient id="ouroCil" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#7A5512"/><stop offset=".35" stop-color="#F8DE92"/>
    <stop offset=".6" stop-color="#C9962C"/><stop offset="1" stop-color="#6E4C10"/>
  </linearGradient>
  <radialGradient id="conta" cx=".35" cy=".3" r=".8">
    <stop offset="0" stop-color="#FFF6D6"/><stop offset=".45" stop-color="#DDB050"/>
    <stop offset="1" stop-color="#6E4C10"/>
  </radialGradient>
  <radialGradient id="azul" cx=".5" cy=".42" r=".6">
    <stop offset="0" stop-color="#4F86E6"/><stop offset=".42" stop-color="#2655B0"/>
    <stop offset=".78" stop-color="#143070"/><stop offset="1" stop-color="#0A1940"/>
  </radialGradient>
  <radialGradient id="raio" cx="{C}" cy="470" r="440" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#FFF6D8" stop-opacity=".55"/>
    <stop offset=".55" stop-color="#FFF6D8" stop-opacity=".12"/>
    <stop offset="1" stop-color="#FFF6D8" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="aura" cx=".5" cy=".5" r=".5">
    <stop offset="0" stop-color="#FFE9A8" stop-opacity=".75"/>
    <stop offset=".6" stop-color="#FFD978" stop-opacity=".18"/>
    <stop offset="1" stop-color="#FFD978" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="brilho" cx=".5" cy=".5" r=".5">
    <stop offset="0" stop-color="#FFF4CC" stop-opacity=".7"/>
    <stop offset="1" stop-color="#FFF4CC" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="vinheta" cx=".5" cy=".46" r=".54">
    <stop offset=".62" stop-color="#000" stop-opacity="0"/>
    <stop offset="1" stop-color="#020818" stop-opacity=".55"/>
  </radialGradient>
  <radialGradient id="vidro" cx=".5" cy=".42" r=".7">
    <stop offset="0" stop-color="#3567D2"/><stop offset=".55" stop-color="#173B8C"/>
    <stop offset="1" stop-color="#0A1A44"/>
  </radialGradient>
  <linearGradient id="reflexo" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".28"/>
    <stop offset=".5" stop-color="#fff" stop-opacity=".04"/>
    <stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="playOuro" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FFF3C9"/><stop offset=".45" stop-color="#EBC264"/>
    <stop offset="1" stop-color="#A8761F"/>
  </linearGradient>
  <linearGradient id="onda" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FFF3C9"/><stop offset="1" stop-color="#E2B653"/>
  </linearGradient>
  <radialGradient id="gravando" cx=".4" cy=".35" r=".7">
    <stop offset="0" stop-color="#FF7A6E"/><stop offset=".55" stop-color="#E0291F"/>
    <stop offset="1" stop-color="#8E0F0A"/>
  </radialGradient>
  <filter id="grao" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="11"/>
    <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  1.2 0 0 0 -.62"/>
  </filter>
  <filter id="graoEscuro" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="2" seed="3"/>
    <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.3 0 0 0 -.6"/>
  </filter>
  <filter id="escovado" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".004 .9" numOctaves="2" seed="5"/>
    <feColorMatrix values="0 0 0 0 .35  0 0 0 0 .22  0 0 0 0 .02  1 0 0 0 -.35"/>
  </filter>
  <filter id="sombra" x="-20%" y="-20%" width="140%" height="150%">
    <feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="#030a20" flood-opacity=".65"/>
  </filter>
  <filter id="sombraAro" x="-5%" y="-5%" width="110%" height="112%">
    <feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#1a0f02" flood-opacity=".45"/>
  </filter>
  <clipPath id="campo"><circle cx="{C}" cy="{C}" r="436"/></clipPath>
  <clipPath id="anel"><path fill-rule="evenodd" d="M{C},12a500,500 0 1 0 .1,0Z M{C},76a436,436 0 1 0 .1,0Z"/></clipPath>
  <clipPath id="tela"><rect x="304" y="352" width="416" height="236" rx="14"/></clipPath>
</defs>

<g filter="url(#sombraAro)">
  <circle cx="{C}" cy="{C}" r="500" fill="url(#ouro)"/>
</g>
<g clip-path="url(#anel)">
  <rect width="1024" height="1024" filter="url(#escovado)" opacity=".55"/>
</g>
<circle cx="{C}" cy="{C}" r="497" fill="none" stroke="#5A3D0C" stroke-width="6"/>
<circle cx="{C}" cy="{C}" r="490" fill="none" stroke="#FFF0BE" stroke-width="2.5" opacity=".7"/>
<circle cx="{C}" cy="{C}" r="451" fill="url(#ouroInv)"/>
<circle cx="{C}" cy="{C}" r="451" fill="none" stroke="#5A3D0C" stroke-width="4"/>
{_contas(470, 72, 8.5)}
<circle cx="{C}" cy="{C}" r="440" fill="#4A3208"/>

<g clip-path="url(#campo)">
  <rect width="1024" height="1024" fill="url(#azul)"/>
  <path d="{_raios(C, 470, 620, 36)}" fill="url(#raio)"/>
  <rect width="1024" height="1024" filter="url(#grao)" opacity=".35"/>
  <rect width="1024" height="1024" filter="url(#graoEscuro)" opacity=".25"/>
  {pontos_svg}
  {estrelas_svg}
  <ellipse cx="{C}" cy="470" rx="330" ry="250" fill="url(#aura)"/>

  <rect width="1024" height="1024" fill="url(#vinheta)"/>
</g>
<circle cx="{C}" cy="{C}" r="437" fill="none" stroke="#FFE7A0" stroke-width="3" opacity=".55"/>

<!-- telão -->
<g filter="url(#sombra)">
  <rect x="494" y="606" width="36" height="58" fill="url(#ouroCil)"/>
  <rect x="412" y="656" width="200" height="30" rx="15" fill="url(#ouroV)"/>
  <rect x="412" y="656" width="200" height="30" rx="15" fill="none" stroke="#5A3D0C" stroke-width="3"/>
  <rect x="282" y="330" width="460" height="280" rx="30" fill="url(#ouroV)"/>
  <rect x="282" y="330" width="460" height="280" rx="30" fill="none" stroke="#5A3D0C" stroke-width="4"/>
  <rect x="290" y="338" width="444" height="264" rx="24" fill="none" stroke="#FFF1C2" stroke-width="2" opacity=".8"/>
  <rect x="298" y="346" width="428" height="248" rx="18" fill="#3E2A06"/>
  <rect x="304" y="352" width="416" height="236" rx="14" fill="url(#vidro)"/>
  <g clip-path="url(#tela)">
    <ellipse cx="{C}" cy="470" rx="170" ry="110" fill="url(#aura)" opacity=".55"/>
    <rect x="304" y="352" width="416" height="236" filter="url(#grao)" opacity=".18"/>
    <path d="M304,352 H560 L420,588 H304Z" fill="url(#reflexo)"/>
  </g>
  <!-- letra projetada (Holyrics) -->
  <g fill="url(#playOuro)">
    <ellipse cx="489" cy="414" rx="13" ry="9.5" transform="rotate(-20 489 414)"/>
    <ellipse cx="537" cy="406" rx="13" ry="9.5" transform="rotate(-20 537 406)"/>
    <rect x="497" y="370" width="5" height="44"/>
    <rect x="545" y="362" width="5" height="44"/>
    <path d="M497,370 L550,362 L550,374 L497,382Z"/>
    <rect x="382" y="440" width="260" height="20" rx="10"/>
    <rect x="352" y="478" width="320" height="20" rx="10"/>
    <rect x="402" y="516" width="220" height="20" rx="10"/>
  </g>
  <rect x="382" y="440" width="260" height="7" rx="3.5" fill="#FFF8DE" opacity=".5"/>
  <rect x="352" y="478" width="320" height="7" rx="3.5" fill="#FFF8DE" opacity=".5"/>
  <rect x="402" y="516" width="220" height="7" rx="3.5" fill="#FFF8DE" opacity=".5"/>
</g>
<!-- ao vivo (OBS) -->
<g fill="none" stroke-linecap="round">
  <path d="M{736 + 58 * math.cos(math.radians(-80)):.1f},{338 + 58 * math.sin(math.radians(-80)):.1f} A58,58 0 0 1 {736 + 58 * math.cos(math.radians(5)):.1f},{338 + 58 * math.sin(math.radians(5)):.1f}" stroke="url(#onda)" stroke-width="11"/>
  <path d="M{736 + 84 * math.cos(math.radians(-80)):.1f},{338 + 84 * math.sin(math.radians(-80)):.1f} A84,84 0 0 1 {736 + 84 * math.cos(math.radians(5)):.1f},{338 + 84 * math.sin(math.radians(5)):.1f}" stroke="url(#onda)" stroke-width="11" opacity=".6"/>
</g>
<g filter="url(#sombra)">
  <circle cx="736" cy="338" r="40" fill="url(#ouro)"/>
  <circle cx="736" cy="338" r="40" fill="none" stroke="#5A3D0C" stroke-width="3"/>
  <circle cx="736" cy="338" r="30" fill="url(#gravando)"/>
  <ellipse cx="728" cy="327" rx="12" ry="8" fill="#fff" opacity=".45"/>
</g>
<path d="M{C - 420},{C - 160} A440,440 0 0 1 {C + 300},{C - 330}" fill="none" stroke="#FFF7D8" stroke-width="10" stroke-linecap="round" opacity=".28"/>
</svg>
"""


def logo_pequena() -> str:
    """Versão sem miúdos para 16 a 48 px: aro, campo azul e telão com play."""
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256">
<defs>
  <linearGradient id="o" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FCE7A6"/><stop offset=".4" stop-color="#C9962C"/>
    <stop offset=".6" stop-color="#F3D27A"/><stop offset="1" stop-color="#7A5512"/>
  </linearGradient>
  <linearGradient id="ov" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFF0BE"/><stop offset=".5" stop-color="#D9A940"/>
    <stop offset="1" stop-color="#A8761F"/>
  </linearGradient>
  <radialGradient id="a" cx=".5" cy=".4" r=".6">
    <stop offset="0" stop-color="#3E74D8"/><stop offset=".7" stop-color="#1D3E8A"/>
    <stop offset="1" stop-color="#0E2257"/>
  </radialGradient>
</defs>
<circle cx="32" cy="32" r="31.5" fill="url(#o)"/>
<circle cx="32" cy="32" r="27" fill="url(#a)"/>
<rect x="13" y="18" width="38" height="25" rx="4" fill="url(#ov)"/>
<rect x="16.5" y="21.5" width="31" height="18" rx="2" fill="#16357A"/>
<rect x="21" y="25" width="22" height="3.2" rx="1.6" fill="#F3D27A"/>
<rect x="19" y="30" width="26" height="3.2" rx="1.6" fill="#F3D27A"/>
<rect x="23" y="35" width="18" height="3.2" rx="1.6" fill="#F3D27A"/>
<circle cx="49" cy="18" r="7" fill="#F3D27A"/>
<circle cx="49" cy="18" r="5.2" fill="#E0291F"/>
<path d="M25 49h14" stroke="url(#ov)" stroke-width="4" stroke-linecap="round"/>
<path d="M32 43v6" stroke="#D9A940" stroke-width="4"/>
</svg>
"""


def _navegador() -> str:
    candidatos = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome") or "",
        shutil.which("msedge") or "",
    ]
    for c in candidatos:
        if c and Path(c).exists():
            return c
    sys.exit("Não achei o Chrome nem o Edge para desenhar o SVG.")


def renderizar(svg: Path, lado: int, saida: Path) -> Image.Image:
    """Desenha o SVG em ``lado`` px com fundo transparente."""
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "p.html"
        html.write_text(
            f'<html><body style="margin:0;background:transparent">'
            f'<img src="{svg.as_uri()}" width="{lado}" height="{lado}" style="display:block">'
            f"</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                _navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                f"--user-data-dir={Path(tmp) / 'perfil'}",
                "--default-background-color=00000000", "--force-device-scale-factor=1",
                f"--window-size={lado},{lado}", f"--screenshot={saida}", html.as_uri(),
            ],
            check=True, capture_output=True, timeout=120,
        )
    return Image.open(saida).convert("RGBA")


def main() -> None:
    grande, pequena = AQUI / "logo.svg", AQUI / "logo-pequeno.svg"
    grande.write_text(logo_detalhada(), encoding="utf-8")
    pequena.write_text(logo_pequena(), encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        g = renderizar(grande, 1024, Path(tmp) / "g.png")
        p = renderizar(pequena, 256, Path(tmp) / "p.png")

    g.save(AQUI / "previa.png")

    def reduzir(img: Image.Image, lado: int) -> Image.Image:
        return img.resize((lado, lado), Image.Resampling.LANCZOS)

    ICONES.mkdir(parents=True, exist_ok=True)
    for lado in (512, 256, 192, 128):
        reduzir(g, lado).save(ICONES / f"logo-{lado}.png", optimize=True)

    # Tela inicial: o iOS e a "máscara" do Android cortam os cantos, então a logo
    # vai menor sobre o marrom do IgrejaKit.
    def em_quadro(lado: int, escala: float) -> Image.Image:
        quadro = Image.new("RGBA", (lado, lado), "#1A120A")
        miolo = reduzir(g, round(lado * escala))
        quadro.alpha_composite(miolo, ((lado - miolo.width) // 2, (lado - miolo.height) // 2))
        return quadro

    em_quadro(180, 0.86).convert("RGB").save(ICONES / "icone-180.png", optimize=True)
    reduzir(g, 192).save(ICONES / "icone-192.png", optimize=True)
    reduzir(g, 512).save(ICONES / "icone-512.png", optimize=True)
    em_quadro(512, 0.72).save(ICONES / "icone-mascara-512.png", optimize=True)
    reduzir(p, 32).save(ICONES / "favicon-32.png", optimize=True)

    # .ico: tamanhos pequenos da versão simples, grandes da detalhada.
    camadas = {16: reduzir(p, 16), 24: reduzir(p, 24), 32: reduzir(p, 32), 48: reduzir(p, 48),
               64: reduzir(g, 64), 128: reduzir(g, 128), 256: reduzir(g, 256)}
    base = camadas[256]
    extras = [camadas[t] for t in (16, 24, 32, 48, 64, 128)]
    for destino in (RAIZ / "packaging" / "icone.ico", ICONES / "favicon.ico"):
        base.save(destino, format="ICO", sizes=[(t, t) for t in camadas], append_images=extras)
    reduzir(g, 256).save(RAIZ / "launcher" / "icone.png", optimize=True)
    for lado in (16, 24, 32):
        reduzir(p, lado).save(RAIZ / "launcher" / f"icone-{lado}.png", optimize=True)
    print("ok:", ", ".join(sorted(f.name for f in ICONES.iterdir())))


if __name__ == "__main__":
    main()
