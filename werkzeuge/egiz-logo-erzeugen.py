"""Erzeugt das EGIZ-Logo (E-Government Innovationszentrum) in allen Fassungen.

Aufruf (im Wurzelordner von a-sit-ci):
  python werkzeuge/egiz-logo-erzeugen.py <BricolageGrotesque[opsz,wdth,wght].ttf>

Benötigt fonttools. Schrift und Verlauf sind dieselben wie beim A-SIT-Logo (werkzeuge/logo-erzeugen.py).

Aufbau („Plakette mit Flaggenschlitz“): Der Name „EGIZ“ steht weiß auf einer Fläche im Verlauf der Flagge.
Die linke Kante ist schräg. Links läuft die Fläche in die zwei Balken der Flagge aus:
Ein Schlitz von einem Drittel der Höhe endet vor dem E.

Erzeugt in egiz/svg/:
  egiz-logo.svg, -schwarz, -weiss               Logo
  egiz-logo-unterzeile.svg, -schwarz, -weiss    Logo mit ausgeschriebenem Namen
und in egiz/symbol/:
  egiz-symbol.svg                               Flagge und E auf einer weißen Kachel
und in hugo/layouts/_partials/:
  logo-egiz.html                                Logo für den Header der Website (Verlauf aus den Tokens)
Danach die PNGs neu erzeugen: node werkzeuge/png-export.mjs
"""

import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "egiz"

AXES = {"wght": 800, "opsz": 96, "wdth": 100}  # Wortmarke, wie A-SIT
AXES_UNTERZEILE = {"wght": 500, "opsz": 24, "wdth": 100}
LETTER_SPACING = -0.02  # em, nach jedem Zeichen
NAME = "E-Government Innovationszentrum"

# Maße in Einheiten der Schrift (1000 pro Geviert, Versalhöhe 660)
SLOPE = 1 / 3  # Schräge der linken Kante, wie die Flagge im A-SIT-Logo
RAND = 95  # Fläche rund um den Namen
FLAGGE = 420  # Länge des Flaggenteils links vom Namen (an der Unterkante gemessen)
SCHLITZ = 1 / 3  # Höhe des Schlitzes als Anteil der Höhe: drei gleiche Drittel wie bei Digital Austria
SCHLITZ_ENDE = 125  # der Schlitz endet so weit links vom E
ABSTAND_UNTERZEILE = 90  # Lücke zwischen Grundlinie und Oberkante der Unterzeile
FLAGGE_SYMBOL = 300  # kürzerer Flaggenteil im Symbol

# Farbverlauf von Digital Austria (siehe logo-erzeugen.py)
FLAG_RATIO = 69.679 / 45
DA_ORIGIN, DA_HEIGHT, DA_CENTER, DA_RADIUS = (1.548, 6.0), 45.0, (8.267, 7.787), (77.9056, 77.5691)
DA_STOPS = [(0.046, "#00A3A6"), (0.149, "#1C7FA0"), (0.275, "#3A5999"), (0.342, "#464B96"), (0.522, "#963286"), (0.8, "#FA0041")]
SCHRIFT = "#FFFFFF"  # Farbe des Namens auf dem Verlauf

# Fassungen: Endung, Farbe der Fläche (None = Verlauf mit weißem Namen, sonst einfarbig mit ausgespartem Namen)
FASSUNGEN = [("", None), ("-schwarz", "#000000"), ("-weiss", "#FFFFFF")]

# Symbol: Kachel wie beim A-SIT-Symbol
KACHEL, KACHEL_RAND, KACHEL_RUNDUNG = 64, 7, 12


def zahl(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Schrift:
    def __init__(self, pfad, achsen):
        self.font = instantiateVariableFont(TTFont(pfad), achsen)
        self.gs, self.cmap, self.hmtx = self.font.getGlyphSet(), self.font.getBestCmap(), self.font["hmtx"]
        self.upem = self.font["head"].unitsPerEm
        self.cap = self.grenzen("H")[3]

    def grenzen(self, ch):
        bp = BoundsPen(self.gs)
        self.gs[self.cmap[ord(ch)]].draw(bp)
        return bp.bounds

    def breite(self, text):
        return sum(self.hmtx[self.cmap[ord(c)]][0] for c in text)

    def setze(self, text, x, grundlinie, k=1.0, ls=0.0):
        """Text als Pfad. x = sichtbare linke Kante. Liefert (Pfad, sichtbare rechte Kante)."""
        pen = SVGPathPen(self.gs, ntos=zahl)
        x -= self.grenzen(text[0])[0] * k
        rechts = x
        for ch in text:
            g = self.cmap[ord(ch)]
            self.gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, grundlinie)))
            if self.grenzen(ch):  # Leerzeichen haben keinen Umriss
                rechts = x + self.grenzen(ch)[2] * k
            x += (self.hmtx[g][0] + ls * self.upem) * k
        return pen.getCommands(), rechts


class Plakette:
    """Fläche mit schräger linker Kante und Flaggenschlitz. Der Name beginnt bei x = 0, Oberkante bei y = 0."""

    def __init__(self, unten, rechts, flagge=FLAGGE):
        self.oben, self.unten = -RAND, unten + RAND
        self.hoehe = self.unten - self.oben
        self.links = -RAND - SLOPE * self.hoehe - flagge
        self.rechts = rechts + RAND
        self.breite = self.rechts - self.links
        y1 = self.oben + self.hoehe * (1 - SCHLITZ) / 2
        y2 = self.oben + self.hoehe * (1 + SCHLITZ) / 2
        kante = lambda y: self.links + SLOPE * (y - self.oben)  # linke, schräge Kante
        self.d = (
            f"M{zahl(self.links)},{zahl(self.oben)}H{zahl(self.rechts)}V{zahl(self.unten)}H{zahl(kante(self.unten))}"
            f"L{zahl(kante(y2))},{zahl(y2)}H{zahl(-SCHLITZ_ENDE)}V{zahl(y1)}H{zahl(kante(y1))}Z"
        )
        self.viewbox = f"{self.links:.0f} {self.oben:.0f} {self.breite:.0f} {self.hoehe:.0f}"

    def verlauf_lage(self):
        """Lage des Verlaufs von Digital Austria, auf die Breite der Fläche gestreckt (Rot am rechten Rand)."""
        k = self.breite / FLAG_RATIO / DA_HEIGHT
        cx = self.links + (DA_CENTER[0] - DA_ORIGIN[0]) * k
        cy = self.oben + (DA_CENTER[1] - DA_ORIGIN[1]) * k
        return (
            'cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" '
            f'gradientTransform="matrix({DA_RADIUS[0] * k:.1f} 0 0 {DA_RADIUS[1] * k:.1f} {cx:.1f} {cy:.1f})"'
        )

    def verlauf(self, gid):
        """Verlauf mit festen Farben, für die eigenständigen SVG-Dateien."""
        stopps = "".join(f'<stop offset="{o:g}" stop-color="{c}"/>' for o, c in DA_STOPS)
        return f'<radialGradient id="{gid}" {self.verlauf_lage()}>{stopps}</radialGradient>'

    def inhalt(self, d_schrift, farbe=None):
        """Fläche und Name. Mit farbe: einfarbig, der Name ist aus der Fläche ausgespart."""
        if farbe:
            maske = (
                f'<mask id="egiz-aussparung"><rect x="{self.links:.0f}" y="{self.oben:.0f}" width="{self.breite:.0f}" height="{self.hoehe:.0f}" fill="#FFFFFF"/>'
                f'<path fill="#000000" d="{d_schrift}"/></mask>'
            )
            return f'<defs>{maske}</defs>\n<path fill="{farbe}" mask="url(#egiz-aussparung)" d="{self.d}"/>'
        return f'<defs>{self.verlauf("egiz-flagge")}</defs>\n<path fill="url(#egiz-flagge)" d="{self.d}"/>\n<path fill="{SCHRIFT}" d="{d_schrift}"/>'


def hugo_partial(p, d_schrift):
    """Hugo-Partial für den Header: Der Verlauf kommt über CSS aus den Tokens der Site."""
    stopps = "\n".join(f'      <stop class="logo__stop-{i}" offset="{o:g}"></stop>' for i, (o, _) in enumerate(DA_STOPS, 1))
    return f"""{{{{- /* Logo EGIZ (Plakette mit Flaggenschlitz, Name in Bricolage Grotesque als Pfade).
     Erzeugt von werkzeuge/egiz-logo-erzeugen.py im Repository a-sit-ci. Nicht von Hand ändern.
     Die Plakette ist höher als die Buchstaben: Die Versalhöhe ist {p.hoehe - 2 * RAND:.0f} von {p.hoehe:.0f} Einheiten,
     die Grundlinie liegt {RAND} Einheiten über der Unterkante.
     Farben: --color-brand-flag-1..6 in der Token-Datei der Site. Der Name ist weiß (Klasse logo__auf-flagge). */ -}}}}
<svg class="logo logo--egiz" viewBox="{p.viewbox}" role="img" aria-label="EGIZ" focusable="false">
  <defs>
    <radialGradient id="logo-egiz-flagge" {p.verlauf_lage()}>
{stopps}
    </radialGradient>
  </defs>
  <path class="logo__flag" fill="url(#logo-egiz-flagge)" d="{p.d}"></path>
  <path class="logo__auf-flagge" fill="{SCHRIFT}" d="{d_schrift}"></path>
</svg>
"""


def main(font_path: str) -> None:
    fett = Schrift(font_path, AXES)
    leicht = Schrift(font_path, AXES_UNTERZEILE)
    cap = fett.cap

    d_egiz, rechts = fett.setze("EGIZ", 0, cap, ls=LETTER_SPACING)

    # Unterzeile: so breit wie der Name
    k = rechts / (leicht.breite(NAME) - leicht.grenzen(NAME[0])[0])
    grundlinie = cap + ABSTAND_UNTERZEILE + leicht.cap * k
    d_name, _ = leicht.setze(NAME, 0, grundlinie, k)

    def svg(p, d_schrift, farbe, label):
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{p.viewbox}" role="img" aria-label="{label}">
<title>{label}</title>
{p.inhalt(d_schrift, farbe)}
</svg>
"""

    kurz, lang = Plakette(cap, rechts), Plakette(grundlinie, rechts)
    (ZIEL / "svg").mkdir(parents=True, exist_ok=True)
    for endung, farbe in FASSUNGEN:
        (ZIEL / "svg" / f"egiz-logo{endung}.svg").write_text(svg(kurz, d_egiz, farbe, "EGIZ"))
        (ZIEL / "svg" / f"egiz-logo-unterzeile{endung}.svg").write_text(svg(lang, d_egiz + d_name, farbe, f"EGIZ – {NAME}"))

    # Hugo-Partial: Logo ohne Unterzeile, gleicher Ausschnitt wie egiz-logo.svg
    (ROOT / "hugo/layouts/_partials/logo-egiz.html").write_text(hugo_partial(kurz, d_egiz))

    # Symbol: Flagge und E auf einer weißen Kachel
    d_e, e_rechts = fett.setze("E", 0, cap)
    sym = Plakette(cap, e_rechts, FLAGGE_SYMBOL)
    s = (KACHEL - 2 * KACHEL_RAND) / sym.breite
    ox = KACHEL_RAND - sym.links * s
    oy = (KACHEL - sym.hoehe * s) / 2 - sym.oben * s
    (ZIEL / "symbol").mkdir(parents=True, exist_ok=True)
    (ZIEL / "symbol" / "egiz-symbol.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {KACHEL} {KACHEL}" role="img" aria-label="EGIZ">
<title>EGIZ</title>
<rect width="{KACHEL}" height="{KACHEL}" rx="{KACHEL_RUNDUNG}" fill="#FFFFFF"/>
<g transform="translate({ox:.2f} {oy:.2f}) scale({s:.5f})">{sym.inhalt(d_e)}</g>
</svg>
""")
    print(f"cap={cap} breite={rechts:.0f} logo={kurz.viewbox} unterzeile={lang.viewbox} k={k:.4f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
