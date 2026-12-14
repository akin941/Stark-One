#!/usr/bin/env python3
"""Generates docs/bringup/kit/assembly-b.html, the second assembly route (STARK-1608).

Route B puts the core device (ESP32, display, six buttons) on the 830-point board alone, so it can
be built and carried on one board. The optional parts (status LED, buzzer, SPI junction, IR) move
to the 400-point board behind it; SD and RC522 stay on the table. The pin map is the same as route
A (assembly.html) and as wiring.pdf, so the same firmware runs on both.

The drawing primitives, the pin contract and its check against the board source come from
gen_kit_assembly.py; this file holds only route B's placement, wires and texts. As there, every
figure and every numbered step comes from one element list.

Usage:  scripts/gen_kit_assembly_b.py            (writes the HTML)
        scripts/gen_kit_assembly_b.py --out FILE (writes it elsewhere; scripts/check.sh compares)
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_kit_assembly as g  # noqa: E402

OUT = g.REPO / "docs" / "bringup" / "kit" / "assembly-b.html"
GPIO, KEYS, J1, J3 = g.GPIO, g.KEYS, g.J1, g.J3
RED, BLK, ORG, YEL, PUR, GRN = g.RED, g.BLK, g.ORG, "#e6a700", "#7b1fa2", "#2e7d32"
TEAL, PINK, BRN = "#00897b", "#c2185b", "#6d4c41"

# ---------------------------------------------------------------------------------------------
# Geometry. The big board is in front; the small board stands behind its right half, the two
# right edges in line, so small-board column s sits behind big-board column s + 33.
# ---------------------------------------------------------------------------------------------
BB = g.Board(30, 254, 63, "BÜYÜK BOARD (830) — ana cihaz")
BB.title_above = False
SB = g.Board(360, 36, 30, "KÜÇÜK BOARD (400) — isteğe bağlı parçalar")
CANVAS = (0, 0, 850, 500)
CORE_VIEW = (0, 222, 720, 268)
CORE_LAST = 6

# The ESP32 lies across the big board's channel turned round: USB ports on the LEFT, antenna on
# the RIGHT. Pin 1 of each header is at the antenna end, so pin N is in column 64 - N; J1 is in
# row i (free hole j, at the back) and J3 in row b (free hole a, at the front).
def esp_col(pin):
    return 64 - pin


def esp_hole(gpio=None, header=None, pin=None):
    if header is None:
        header, pin = g.header_of(gpio)
    return BB.pt(esp_col(pin), "j" if header == "J1" else "a")


def espname(gpio=None, header=None, pin=None, label=None):
    if header is None:
        header, pin = g.header_of(gpio)
    col = esp_col(pin)
    side = ("arka kenar, dış delik (j%d)" % col if header == "J1"
            else "ön kenar, dış delik (a%d)" % col)
    return "ESP32 <b>%s</b> pini (%s-%d) — büyük board, <b>%d. sütun</b>, %s" % (
        label or ("GPIO%d" % gpio), header, pin, col, side)


def bbname(col, row):
    if row in ("T+", "T-", "B-"):
        rail = {"T+": "üst <b>kırmızı (+) ray = 3V3</b>", "T-": "üst <b>mavi (−) ray = GND</b>",
                "B-": "alt <b>mavi (−) ray = GND</b>"}[row]
        return "büyük board, %s, %d. sütun hizası" % (rail, col)
    half = "üst yarı" if row in g.UPPER else "alt yarı"
    return "büyük board, <b>%d. sütun, %s</b> (%s%d)" % (col, half, row, col)


def sbname(col, row):
    if row in ("B+", "B-"):
        rail = {"B+": "alt <b>kırmızı (+) ray = 5V</b>", "B-": "alt <b>mavi (−) ray = GND</b>"}[row]
        return "küçük board, %s, %d. sütun hizası" % (rail, col)
    half = "üst yarı" if row in g.UPPER else "alt yarı"
    return "küçük board, <b>%d. sütun, %s</b> (%s%d)" % (col, half, row, col)


def esp32():
    x0, x1 = BB.cx(42) - 26, BB.cx(63) + 15
    yt, yb = BB.pt(1, "j")[1] + 4, BB.pt(1, "a")[1] - 4
    s = ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#1f2a3a" '
         'stroke="#000"/>' % (x0, yt, x1 - x0, yb - yt))
    s += ('<rect x="%.1f" y="%.1f" width="88" height="%.1f" fill="#b0b7bf" stroke="#666"/>'
          % (x1 - 90, yt + 18, yb - yt - 36))
    s += ('<rect x="%.1f" y="%.1f" width="14" height="%.1f" fill="#c9a227" opacity="0.5"/>'
          % (x1 - 16, yt + 18, yb - yt - 36))
    s += ('<text x="%.1f" y="%.1f" font-size="8" font-weight="bold" text-anchor="middle">'
          'ESP32-S3</text><text x="%.1f" y="%.1f" font-size="7" text-anchor="middle">N16R8'
          '</text>' % (x1 - 52, (yt + yb) / 2 - 2, x1 - 52, (yt + yb) / 2 + 8))
    s += ('<text x="%.1f" y="%.1f" font-size="6" text-anchor="middle" transform="rotate(90 '
          '%.1f %.1f)">anten</text>' % (x1 - 9, (yt + yb) / 2, x1 - 9, (yt + yb) / 2))
    for ly in (yt + 24, yb - 32):
        s += ('<rect x="%.1f" y="%.1f" width="14" height="10" rx="2" fill="#9e9e9e" '
              'stroke="#444"/>' % (x0 - 2, ly - 2))
    s += ('<text x="%.1f" y="%.1f" font-size="6" fill="#fff" text-anchor="middle">2× USB-C</text>'
          % (x0 + 30, (yt + yb) / 2 + 3))
    for i in range(22):
        c = esp_col(i + 1)
        for hdr, row, ty in ((J1, "i", yt + 13), (J3, "b", yb - 12)):
            px, py = BB.pt(c, row)
            s += ('<rect x="%.1f" y="%.1f" width="5" height="5" fill="#e0b84a" stroke="#7a5d10" '
                  'stroke-width="0.5"/>' % (px - 2.5, py - 2.5))
            name = hdr[i]
            col = "#ff8a80" if name in ("3V3", "5V") else ("#bdbdbd" if name == "G" else "#fff")
            s += ('<text x="%.1f" y="%.1f" font-size="5.2" fill="%s" text-anchor="middle">%s'
                  '</text>' % (px, ty, col, name))
    s += ('<text x="%.1f" y="%.1f" font-size="7" font-weight="bold" fill="#fff">J1</text>'
          % (x0 + 14, yt + 13))
    s += ('<text x="%.1f" y="%.1f" font-size="7" font-weight="bold" fill="#fff">J3</text>'
          % (x0 + 14, yb - 11))
    return s, (x1 - 52, yt + 30)


def free_holes():
    s = ""
    for c in range(42, 64):
        for r in ("a", "j"):
            s += ('<circle cx="%.1f" cy="%.1f" r="4" fill="none" stroke="#f9a825" '
                  'stroke-width="1.6"/>' % BB.pt(c, r))
    return s, (BB.cx(52), BB.pt(1, "a")[1] + 12)


def usb_cable():
    x = BB.cx(42) - 28
    y = BB.pt(1, "h")[1] + 6
    s = ('<path d="M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f" fill="none" '
         'stroke="#555" stroke-width="6" stroke-linecap="round"/>'
         % (x, y, x - 14, y, x - 28, y, x - 28, y - 16, x - 28, BB.y - 30))
    s += ('<text x="%.1f" y="%.1f" font-size="7" font-weight="bold" text-anchor="end">USB → '
          'bilgisayar</text>' % (x - 34, BB.y - 22))
    return s, (x - 20, y + 12)


# Wire routes ----------------------------------------------------------------------------------
def arc(p1, p2, color, t=0.3):
    """Two holes on the big board's back half: the wire arcs back over the top rails."""
    up = 10 + 0.22 * abs(p2[0] - p1[0])
    ctl = ((p1[0] + p2[0]) / 2, min(p1[1], p2[1]) - up)
    svg, _ = g.quad(p1, p2, ctl, color)
    # NOTE: the badge sits at the end where the arcs are spread apart (t from the ESP32 end); at
    # the midpoint, arcs between neighbouring columns would stack their badges.
    pt = tuple((1 - t) ** 2 * p1[k] + 2 * t * (1 - t) * ctl[k] + t * t * p2[k] for k in (0, 1))
    return svg, pt


LANE_X = {"BLK": BB.cx(32) - 2, 48: BB.cx(33) + 4, 47: BB.cx(33) + 10}


def front_route(hole, lane_x, k, dest, color, via_row=None, fem=False):
    """A J3 hole faces the front: down, left along the board's front edge, up through the gap
    between display and ESP32, then across to the destination."""
    ylow = BB.pt(1, "a")[1] + 7 + 3 * k
    yd = dest[1] if via_row is None else via_row
    pts = [hole, (hole[0], ylow), (lane_x, ylow), (lane_x, yd), (dest[0], yd)]
    if pts[-1] != dest:
        pts.append(dest)
    return g.ortho(pts, color, fem_end=fem)


def right_route(hole, k, dest, color):
    """A J3 hole to the RC522 on the right: down, right past the antenna end, up to the pin."""
    ylow = BB.pt(1, "a")[1] + 7 + 3 * k
    xr = BB.x + BB.w + 6 + 4 * k
    yr = 222 + 4 * k
    return g.ortho([hole, (hole[0], ylow), (xr, ylow), (xr, yr), (dest[0], yr), dest], color,
                   fem_end=True)


def up_bb_to_sb(p1, p2, color, fem2=False):
    return g.bez(p1, p2, (p1[0], p1[1] - 40), (p2[0], p2[1] + 40), color, fem2=fem2)


def mod_to(pin, p2, color):
    return g.bez(p2, pin, (p2[0], p2[1] + (40 if p2[1] < 230 else -40)), (pin[0], pin[1] + 30),
                 color, fem2=True)


# ---------------------------------------------------------------------------------------------
# The build
# ---------------------------------------------------------------------------------------------
ELEMENTS = []


def add(stage, draw, step=None, layer=1, frm=None, to=None, kind=None):
    ELEMENTS.append({"stage": stage, "draw": draw, "step": step, "layer": layer,
                     "frm": frm, "to": to, "kind": kind})


def wire(stage, draw, frm, to, color, kind="E-E", extra=""):
    text = g.wire_step(frm, to, color, "erkek-erkek" if kind == "E-E"
                       else "dişi-erkek (dişi ucu modüle)") + extra
    add(stage, draw, text, layer=3, frm=frm, to=to, kind=kind)


def short(stage, p1, p2, color, frm, to, text, bulge=(6, 0)):
    add(stage, lambda: g.jumper(p1, p2, color, bulge), text, frm=frm, to=to, kind="E-E")


# Stage 1 — big board rails ---------------------------------------------------------------------
for r, col, nm in (("T+", RED, "Üst kırmızı (+) ray"), ("T-", BLK, "Üst mavi (−) ray"),
                   ("B-", BLK, "Alt mavi (−) ray")):
    p1, p2 = BB.pt(30, r), BB.pt(34, r)
    bul = (0, -7) if r.startswith("T") else (0, 7)
    add(1, (lambda p1=p1, p2=p2, col=col, bul=bul: g.jumper(p1, p2, col, bul)),
        "%s: aynı rayın <b>30. ve 34. sütun</b> hizasındaki iki deliğini kısa bir kabloyla "
        "birleştir (köprü). <span class='sw' style='background:%s'></span> %s, erkek-erkek." % (
            nm, col, g.COLNAME[col]),
        frm="%s, 30. sütun" % nm, to="aynı ray, 34. sütun", kind="E-E")

# Stage 2 — ESP32 ------------------------------------------------------------------------------
add(2, esp32, None, layer=2)
add(2, free_holes, None, layer=4)

# Stage 3 — USB --------------------------------------------------------------------------------
add(3, usb_cable, None, layer=4)

# Stage 4 — power: all three are short jumpers next to the ESP32 --------------------------------
short(4, esp_hole(header="J1", pin=1), BB.pt(esp_col(1), "T+"), RED,
      "j63 (ESP32 3V3, J1-1)", "üst + ray (3V3)",
      "Kısa kırmızı kablo: <b>j63</b> (ESP32'nin <b>3V3</b> pini, J1-1) → hemen üstündeki "
      "<b>kırmızı (+) ray</b>. Bu ray artık 3V3'tür.", bulge=(-7, 0))
short(4, esp_hole(header="J1", pin=22), BB.pt(esp_col(22), "T-"), BLK,
      "j42 (ESP32 G, J1-22)", "üst − ray (GND)",
      "Kısa siyah kablo: <b>j42</b> (ESP32'nin <b>G</b> pini, J1-22) → hemen üstündeki "
      "<b>mavi (−) ray</b>.", bulge=(7, 0))
short(4, esp_hole(header="J3", pin=1), BB.pt(esp_col(1), "B-"), BLK,
      "a63 (ESP32 G, J3-1)", "alt − ray (GND)",
      "Kısa siyah kablo: <b>a63</b> (ESP32'nin <b>G</b> pini, J3-1) → hemen altındaki "
      "<b>mavi (−) ray</b>.", bulge=(-7, 0))

# Stage 5 — buttons ----------------------------------------------------------------------------
BUTTON_AT = {"UP": (5, "upper"), "DOWN": (5, "lower"), "LEFT": (2, "straddle"),
             "RIGHT": (8, "straddle"), "OK": (11, "straddle"), "BACK": (14, "straddle")}
for name, gpio in KEYS:
    c, place = BUTTON_AT[name]
    rt, rb = g.BUTTON_ROWS[place]
    legs = "%s%d, %s%d, %s%d, %s%d" % (rt, c, rt, c + 2, rb, c, rb, c + 2)
    if place == "straddle":
        text = ("<b>%s</b> butonu oluğun üstüne: bacakları <b>%s</b> (ikisi üst, ikisi alt yarıda)."
                % (name, legs))
    else:
        half = "üst" if place == "upper" else "alt"
        text = ("<b>%s</b> butonu <b>%s yarıya</b> (oluğa değil): bacakları <b>%s</b>. Takmadan "
                "önce multimetreyle bak: <b>basmadan bip veren iki bacak aynı sütuna</b> (biri %s, "
                "biri %s sırası) gelmeli; gelmiyorsa butonu 90° çevir." % (name, half, legs, rt, rb))
    add(5, (lambda c=c, name=name, place=place: g.button(c, name, place, BB)), text,
        frm="%s butonu" % name, to=legs, kind="buton", layer=2)
    p1 = esp_hole(gpio)
    frm = espname(gpio, label="GPIO%d (%s)" % (gpio, name))
    if place == "lower":
        # NOTE: a wire straight to a5 would lie over UP and DOWN; this one goes round the board's
        # left end and comes in along row a.
        p2 = BB.pt(c, "a")
        yl, xl = BB.pt(1, "a")[1] + 6, BB.cx(1) - 11
        wire(5, (lambda p1=p1, p2=p2, yl=yl, xl=xl: g.ortho(
                [p1, (p1[0], BB.y - 8), (xl, BB.y - 8), (xl, yl), (p2[0], yl), p2], GRN)),
             frm, bbname(c, "a"), GRN,
             extra=" Kabloyu butonların üstünden değil, board'un sol ucundan dolaştır.")
    else:
        p2 = BB.pt(c, "j")
        wire(5, (lambda p1=p1, p2=p2: arc(p1, p2, GRN, t=0.8)), frm, bbname(c, "j"), GRN)
    gnd_row, rail = {"straddle": ("a", "B-"), "upper": ("j", "T-"), "lower": ("a", "B-")}[place]
    rail_txt = "üstteki" if rail == "T-" else "alttaki"
    short(5, BB.pt(c + 2, gnd_row), BB.pt(c + 2, rail), BLK,
          "%s%d" % (gnd_row, c + 2), "%s − ray (GND)" % rail_txt.replace("teki", ""),
          "Kısa siyah kablo: <b>%s%d</b> → %s <b>mavi (−) ray</b> (%s butonunun GND'si)."
          % (gnd_row, c + 2, rail_txt, name))

# Stage 6 — display ----------------------------------------------------------------------------
DCOL = {name: 20 + i for i, name in enumerate(g.DISPLAY_PINS)}
add(6, lambda: g.display_on_board([DCOL[n] for n in g.DISPLAY_PINS], "f", BB),
    "Ekranı tak: pinleri <b>üst yarının en alt sırasına, f20 … f26</b> (oluğun hemen arkası; "
    "soldan GND, VCC, SCL, SDA, RES, DC, BLK). Ekranın yüzü yukarı bakar, gövdesi oluğun ve alt "
    "yarının üstüne yatar; ön kenardan 1 cm'den az taşar.",
    frm="GMT130 ekran", to="f20 … f26", kind="modül", layer=2)
short(6, BB.pt(DCOL["GND"], "j"), BB.pt(DCOL["GND"], "T-"), BLK, "j20", "üst − ray (GND)",
      "Kısa siyah kablo: <b>j20</b> (ekran GND) → hemen üstündeki <b>mavi (−) ray = GND</b>.",
      bulge=(-6, 0))
short(6, BB.pt(DCOL["VCC"], "j"), BB.pt(DCOL["VCC"], "T+"), RED, "j21", "üst + ray (3V3)",
      "Kısa kırmızı kablo: <b>j21</b> (ekran VCC) → üstteki <b>kırmızı (+) ray = 3V3</b> (mavi "
      "rayın üstünden atlar).")
for key, pin, color in (("tft_sclk", "SCL", "#1565c0"), ("tft_mosi", "SDA", "#0288d1"),
                        ("tft_rst", "RES", "#455a64"), ("tft_dc", "DC", "#6d4c41")):
    p1, p2 = esp_hole(GPIO[key]), BB.pt(DCOL[pin], "i")
    wire(6, (lambda p1=p1, p2=p2, color=color: arc(p1, p2, color)),
         espname(GPIO[key], label="GPIO%d (ekran %s)" % (GPIO[key], pin)), bbname(DCOL[pin], "i"),
         color)
_p1, _p2 = esp_hole(GPIO["tft_bl"]), BB.pt(DCOL["BLK"], "h")
wire(6, lambda: front_route(_p1, LANE_X["BLK"], 0, _p2, "#9e9d24"),
     espname(GPIO["tft_bl"], label="GPIO21 (ekran BLK)"), bbname(DCOL["BLK"], "h"), "#9e9d24",
     extra=" Bu pin ön kenarda: kabloyu önden, ekranla ESP32 arasındaki boşluktan geçir.")

# Stage 7 — small board: rails and the status LED ----------------------------------------------
short(7, BB.pt(44, "T-"), SB.pt(11, "B-"), BLK, "büyük board üst − ray, 44. sütun",
      "küçük board alt − ray, 11. sütun",
      "Siyah kablo: büyük board'un <b>üst mavi (−) rayı, 44. sütun hizası</b> → küçük board'un "
      "<b>alt mavi (−) rayı, 11. sütun hizası</b>. Küçük board'un GND'si budur.", bulge=(8, 0))
wire(7, lambda: up_bb_to_sb(esp_hole(header="J1", pin=21), SB.pt(10, "B+"), ORG),
     espname(header="J1", pin=21, label="5V"), sbname(10, "B+"), ORG,
     extra=" Bu ray artık <b>5V</b>'tur: ona yalnız SD modülü ve IR LED dalı bağlanır.")
wire(7, lambda: up_bb_to_sb(esp_hole(GPIO["led_status"]), SB.pt(20, "a"), YEL),
     espname(GPIO["led_status"]), sbname(20, "a"), YEL)
add(7, lambda: g.resistor(SB.pt(20, "c"), SB.pt(23, "c"), "330 Ω"),
    "<b>330 Ω</b> direnç (turuncu-turuncu-kahverengi): <b>c20 ↔ c23</b> (küçük board). Direncin "
    "yönü yoktur.", frm="330 Ω", to="c20 ↔ c23 (küçük)", kind="direnç")
add(7, lambda: g.led(SB.pt(23, "e"), SB.pt(24, "e"), "#ffeb3b", "LED"),
    "LED: <b>uzun bacak (+) e23</b>, <b>kısa bacak (−) e24</b> (küçük board). Düz kenar kısa "
    "bacak tarafıdır.", frm="LED", to="anot e23, katot e24 (küçük)", kind="LED")
short(7, SB.pt(24, "a"), SB.pt(24, "B-"), BLK, "a24 (küçük)", "küçük alt − ray",
      "Kısa siyah kablo: <b>a24</b> → hemen altındaki <b>mavi (−) ray</b> (küçük board).")

# Stage 8 — buzzer -----------------------------------------------------------------------------
wire(8, lambda: up_bb_to_sb(esp_hole(GPIO["buzzer"]), SB.pt(26, "j"), PUR),
     espname(GPIO["buzzer"]), sbname(26, "j"), PUR)
add(8, lambda: g.resistor(SB.pt(26, "i"), SB.pt(29, "i"), "100 Ω"),
    "<b>100 Ω</b> direnç (kahverengi-siyah-kahverengi): <b>i26 ↔ i29</b> (küçük board).",
    frm="100 Ω", to="i26 ↔ i29 (küçük)", kind="direnç")
add(8, lambda: g.buzzer(29, SB),
    "Pasif buzzer: <b>+ bacağı f29</b>, <b>öbür bacağı e29</b> — oluğun tam üstüne oturur "
    "(küçük board).", frm="buzzer", to="+ f29, − e29 (küçük)", kind="buzzer", layer=2)
short(8, SB.pt(29, "a"), SB.pt(29, "B-"), BLK, "a29 (küçük)", "küçük alt − ray",
      "Kısa siyah kablo: <b>a29</b> → alttaki <b>mavi (−) ray</b> (küçük board).")

# Stage 9 — SD and the SPI junction on the small board ------------------------------------------
JCOL = {"SCK": 15, "MOSI": 17, "MISO": 19}
for key, nm, color in (("sclk", "SCK", TEAL), ("mosi", "MOSI", PINK), ("miso", "MISO", BRN)):
    wire(9, (lambda key=key, nm=nm, color=color: up_bb_to_sb(esp_hole(GPIO[key]),
                                                             SB.pt(JCOL[nm], "a"), color)),
         espname(GPIO[key], label="GPIO%d (%s)" % (GPIO[key], nm)), sbname(JCOL[nm], "a"), color)
SDMOD = g.Module(40, 122, "HW-203 SD modülü",
                 ["GND", "3V3", "5V", "CS", "MOSI", "SCK", "MISO", "GND2"], "#0d47a1")
RC522 = g.Module(705, 132, "RC522", ["SDA", "SCK", "MOSI", "MISO", "IRQ", "GND", "RST", "3.3V"],
                 "#1b5e20")


def module_svg(mod):
    return lambda: (mod.svg(), (mod.x + mod.w / 2, 84))


def mod_wire(stage, mod, pin, color, dest, dest_name, draw=None):
    pp = mod.pin(pin)
    mname = "%s <b>%s</b> pini" % (mod.title, html.escape(pin))
    wire(stage, draw or (lambda: mod_to(pp, dest, color)), mname, dest_name, color, kind="D-E")


add(9, module_svg(SDMOD), None, layer=2)
mod_wire(9, SDMOD, "GND", BLK, SB.pt(2, "B-"), sbname(2, "B-"))
mod_wire(9, SDMOD, "5V", ORG, SB.pt(1, "B+"), sbname(1, "B+"))
_cs = esp_hole(GPIO["sd_cs"])
mod_wire(9, SDMOD, "CS", "#3949ab", _cs, espname(GPIO["sd_cs"]),
         draw=lambda: g.bez(_cs, SDMOD.pin("CS"), (_cs[0], _cs[1] - 60),
                            (SDMOD.pin("CS")[0], SDMOD.pin("CS")[1] + 40), "#3949ab", fem2=True))
for nm, color in (("MOSI", PINK), ("SCK", TEAL), ("MISO", BRN)):
    mod_wire(9, SDMOD, nm, color, SB.pt(JCOL[nm], "c"), sbname(JCOL[nm], "c"))

# Stage 10 — RC522, on the table right of the boards --------------------------------------------
add(10, module_svg(RC522), None, layer=2)
for pin, key, k, color in (("SDA", "nfc_spi_cs", 3, "#00838f"), ("RST", "nfc_spi_rst", 4, "#ad1457")):
    h, pp = esp_hole(GPIO[key]), RC522.pin(pin)
    mod_wire(10, RC522, pin, color, h, espname(GPIO[key]),
             draw=lambda h=h, pp=pp, k=k, color=color: right_route(h, k, pp, color))
for nm, color in (("SCK", TEAL), ("MOSI", PINK), ("MISO", BRN)):
    mod_wire(10, RC522, nm, color, SB.pt(JCOL[nm], "d"), sbname(JCOL[nm], "d"))
mod_wire(10, RC522, "GND", BLK, BB.pt(60, "T-"), bbname(60, "T-"))
mod_wire(10, RC522, "3.3V", RED, BB.pt(61, "T+"), bbname(61, "T+"))

# Stage 11 — IR receiver -----------------------------------------------------------------------
add(11, lambda: g.ir_module((2, 3, 4), "e", SB),
    "IR alıcı modülünü küçük board'a tak: pinleri <b>e2, e3, e4</b> (alt yarının en üst sırası; "
    "gövde oluğun üstüne yatar). Şekildeki sıra S, +, −. Senin modülünde sıra farklıysa her pini "
    "yazısına göre bağla: <b>S</b> GPIO48'e, <b>+</b> 3V3'e, <b>−</b> GND'ye.",
    frm="IR alıcı modülü", to="e2 e3 e4 (küçük)", kind="modül", layer=2)
_h48, _d48 = esp_hole(GPIO["ir_rx"]), SB.pt(2, "a")
wire(11, lambda: front_route(_h48, LANE_X[48], 1, _d48, BRN, via_row=SB.pt(1, "B+")[1] + 14),
     espname(GPIO["ir_rx"], label="GPIO48 (IR_RX)"), sbname(2, "a"), BRN,
     extra=" Pin ön kenarda: kabloyu önden, ekranla ESP32 arasındaki boşluktan geçir.")
add(11, lambda: g.bez(BB.pt(36, "T+"), SB.pt(3, "a"), (BB.cx(36), BB.y - 10),
                      (SB.cx(3), SB.pt(3, "a")[1] + 30), RED),
    g.wire_step(bbname(36, "T+"), sbname(3, "a"), RED, "erkek-erkek") + " (IR alıcının 3V3'ü.)",
    layer=3, frm="büyük board üst + ray, 36. sütun", to="a3 (küçük)", kind="E-E")
short(11, SB.pt(4, "a"), SB.pt(4, "B-"), BLK, "a4 (küçük)", "küçük alt − ray",
      "Kısa siyah kablo: <b>a4</b> → alttaki <b>mavi (−) ray</b> (küçük board).")

# Stage 12 — IR transmitter --------------------------------------------------------------------
add(12, lambda: g.transistor((8, 9, 10), "c", SB),
    "<b>BC337-40</b> transistör: yazılı düz yüzü <b>sana bakarken</b> bacakları soldan sağa "
    "<b>C, B, E</b> → <b>c8, c9, c10</b> (küçük board).",
    frm="BC337", to="C c8, B c9, E c10 (küçük)", kind="transistör", layer=2)
add(12, lambda: g.resistor(SB.pt(9, "e"), SB.pt(13, "e"), "1 kΩ", label_dy=-6),
    "<b>1 kΩ</b> direnç (kahverengi-siyah-kırmızı): <b>e9 ↔ e13</b>.",
    frm="1 kΩ", to="e9 ↔ e13 (küçük)", kind="direnç")
add(12, lambda: g.resistor(SB.pt(9, "a"), SB.pt(9, "B-"), "10 kΩ", label_dy=4),
    "<b>10 kΩ</b> direnç (kahverengi-siyah-turuncu): bir bacağı <b>a9</b>, öbürü hemen altındaki "
    "<b>mavi (−) ray</b>.", frm="10 kΩ", to="a9 ↔ küçük alt − ray", kind="direnç")
short(12, SB.pt(10, "a"), SB.pt(11, "B-"), BLK, "a10 (küçük)", "küçük alt − ray",
      "Kısa siyah kablo: <b>a10</b> (emiter) → alttaki <b>mavi (−) ray</b>.")
add(12, lambda: g.led(SB.pt(7, "e"), SB.pt(8, "e"), "#b3e5fc", "IR LED"),
    "<b>IR LED</b> (şeffaf/mavimsi): <b>uzun bacak (+) e7</b>, <b>kısa bacak (−) e8</b>. LED'in "
    "ucu board'un dışına baksın (bacakları hafif bükebilirsin).",
    frm="IR LED", to="anot e7, katot e8 (küçük)", kind="LED")
add(12, lambda: g.resistor(SB.pt(7, "a"), SB.pt(5, "B+"), "33 Ω", label_dy=-2),
    "<b>33 Ω</b> direnç (turuncu-turuncu-siyah): bir bacağı <b>a7</b>, öbürü alttaki "
    "<b>kırmızı (+) ray = 5V</b> (5. sütun hizası; mavi rayın üstünden atlar).",
    frm="33 Ω", to="a7 ↔ küçük alt + ray (5V)", kind="direnç")
_h47, _d47 = esp_hole(GPIO["ir_tx"]), SB.pt(13, "c")
wire(12, lambda: front_route(_h47, LANE_X[47], 2, _d47, "#ad1457", via_row=SB.pt(1, "B+")[1] + 20),
     espname(GPIO["ir_tx"], label="GPIO47 (IR_TX)"), sbname(13, "c"), "#ad1457",
     extra=" Pin ön kenarda: kabloyu önden, ekranla ESP32 arasındaki boşluktan geçir.")


# ---------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------
def scene(stage, fade=True):
    layers = {k: [] for k in range(5)}
    badges = []
    n = 0
    for e in ELEMENTS:
        if e["stage"] > stage:
            continue
        svg, bxy = e["draw"]()
        if e["stage"] != stage and fade:
            svg = '<g opacity="0.28">%s</g>' % svg
        layers[e["layer"]].append(svg)
        if e["stage"] == stage and fade and e["step"]:
            n += 1
            badges.append('<g><circle cx="%.1f" cy="%.1f" r="6.2" fill="#fff" stroke="#c62828" '
                          'stroke-width="1.6"/><text x="%.1f" y="%.1f" font-size="7.5" '
                          'font-weight="bold" text-anchor="middle" fill="#c62828" '
                          'dominant-baseline="central">%d</text></g>'
                          % (bxy[0], bxy[1], bxy[0], bxy[1], n))
    body = (SB.svg() if stage > CORE_LAST or not fade else "") + BB.svg()
    for k in range(5):
        body += "".join(layers[k])
    return body + "".join(badges)


def steps_of(stage):
    return [e for e in ELEMENTS if e["stage"] == stage and e["step"]]


STAGES = [
    dict(n=1, title="Büyük board'u yerleştir ve rayları hazırla",
         need="Büyük (830) breadboard · 3 kısa erkek-erkek kablo · kâğıt bant ve kalem · "
              "multimetre",
         pre=["Büyük board'u önüne, uzun kenarı sana paralel koy; sütun numaraları (1, 5, 10 … 60) "
              "<b>soldan sağa</b> okunsun. Ana cihazın hepsi bu board'a takılır.",
              "Rayları bantla etiketle: <b>üst kırmızı (+) = 3V3</b>, <b>üst mavi (−) = GND</b>, "
              "<b>alt mavi (−) = GND</b>, <b>alt kırmızı (+) = KULLANMA</b>. Bu yolda büyük "
              "board'da 5V hiç yoktur."],
         post=["Küçük board'u şimdilik kenara koy; ona yalnız isteğe bağlı aşamalarda (7–12) "
               "gerek var."],
         check="USB hiçbir yere bağlı değil. Multimetre <b>süreklilik (bip)</b>: üst − ray 1. "
               "sütun ↔ 60. sütun <b>bip</b>; üst + ray 1. ↔ 60. sütun <b>bip</b>; alt − ray 1. ↔ "
               "60. sütun <b>bip</b>; + ray ↔ − ray <b>bip YOK</b>.",
         trouble="+ ile − arasında bip varsa bir köprü yanlış sıraya takılmıştır: köprüleri tek "
                 "tek çıkararak hangisi olduğunu bul.",
         zoom=(240, 246, 240, 202)),
    dict(n=2, title="ESP32'yi büyük board'un sağına tak",
         need="ESP32-S3 N16R8 kartı (pin başlıkları lehimli)",
         pre=["Kartı tanı: bir ucunda gümüş metal kutu ve anten, öbür ucunda iki USB-C portu var. "
              "Uzun kenarlarda birer pin sırası var: <b>J1</b> (ilk iki pinin yanında <b>3V3</b> "
              "yazar) ve <b>J3</b> (ilk pini <b>G</b>).",
              "Bu yolda kart <b>ters</b> durur: <b>USB portları SOLDA, metal kutu (anten) "
              "SAĞDA</b>. Böylece <b>J1 arka kenarda</b> (senden uzak), <b>J3 ön kenarda</b> "
              "olur ve USB kablosu ekranla kartın arasındaki boşluktan arkaya çıkar.",
              "Kartı büyük board'un <b>sağ ucuna</b>, oluğun üstüne getir: J1 pinleri <b>üst "
              "yarının i sırasına</b>, J3 pinleri <b>alt yarının b sırasına</b>; anten ucundaki "
              "ilk pinler <b>63. sütuna</b>, USB ucundaki son pinler <b>42. sütuna</b> gelsin. "
              "Kural: <b>pin N, 64 − N. sütunda</b> (J1-1 → 63, J1-22 → 42).",
              "Tüm pinler deliklerin tam üstündeyken iki başparmağınla kartın iki ucuna eşit ve "
              "yavaşça bastır. Kartı sallama; pin bükülürse çıkar, düzelt, tekrar dene."],
         post=["Sarı halkalı delikler (arkada j42…j63, önde a42…a63) her pinin <b>tek boş "
               "deliğidir</b>. ESP32'ye giden her kablo bu deliklerden birine takılır."],
         check="Arka kenarda her pinin dışında 1 boş delik (j sırası), ön kenarda 1 boş delik "
               "(a sırası) görünüyor. 63. sütunda arka tarafta 3V3, ön tarafta G yazan pinler var.",
         trouble="Bir kenarda hiç boş delik kalmıyorsa kartın bu board için bir sıra geniştir: "
                 "bu yol olmaz, <code>assembly.pdf</code>'teki yol A'yı kullan (orada da aynı "
                 "durum için bir çözüm var).",
         zoom=(380, 240, 350, 214)),
    dict(n=3, title="Firmware'i yükle (henüz hiçbir şey bağlı değil)",
         need="USB-C <b>veri</b> kablosu (yalnız şarj kablosu olmasın) · bilgisayar",
         pre=["Kabloyu kartın <b>UART</b> yazan USB-C portuna tak (bazı kopya kartlarda <b>COM</b> "
              "yazar). Kablo sola çıkar; hemen yukarı, board'un arkasına doğru kıvır.",
              "Bilgisayarda firmware'i derle ve yükle (komutlar aşağıda). Firmware yol A ile "
              "aynıdır."],
         cmds=True,
         post=["Yükleme ve test bitince <b>USB kablosunu çıkar</b>. Bundan sonra her aşamada sıra "
               "hep aynı: <b>USB çıkar → parçaları tak → kontrol et → USB tak → test et</b>."],
         check="Konsolda <code>boot: stark-one …</code> satırları, kart adı <code>devkitc1-kit</code>, "
               "<code>boot: ui_ready in … ms</code>; reset döngüsü yok. <code>storage: no card</code> "
               "ve NFC'nin bulunamadığını söyleyen satır normaldir.",
         trouble="<i>Failed to connect</i>: BOOT düğmesini basılı tut, RST'ye bir kez bas, BOOT'u "
                 "bırak, yükleme komutunu tekrar çalıştır. Port görünmüyorsa başka kablo dene.",
         zoom=(300, 222, 430, 232)),
    dict(n=4, title="Güç kabloları: 3V3 ve GND",
         need="3 kısa erkek-erkek kablo (1 kırmızı, 2 siyah) · multimetre",
         pre=["USB takılı değil."],
         post=[],
         check="USB'yi tak. Multimetre <b>DC V (20 V)</b>: siyah prob − raya, kırmızı prob üst + "
               "raya → <b>3,20–3,40 V</b> (1. ve 60. sütun hizasında ayrı ayrı ölç). Alt + ray "
               "<b>0 V</b> olmalı. Kart ısınmıyor. Sonra USB'yi çıkar.",
         trouble="0 V ise kablo pinin yanındaki boş deliğe takılı değildir. Kart ısınıyor veya güç "
                 "LED'i sönüyorsa hemen USB'yi çek: kırmızı kablo bir − raya gitmiş olabilir.",
         zoom=(520, 240, 210, 214)),
    dict(n=5, title="Altı buton (oyun kolu düzeni)",
         need="6 adet 6×6 mm 4 bacaklı buton · 12 erkek-erkek kablo (6 yeşil, 6 kısa siyah) · "
              "multimetre",
         pre=["USB takılı değil.",
              "Butonlar oyun kolu gibi dizilir: solda yön tuşları artı şeklinde (UP üstte, DOWN "
              "altta, LEFT ve RIGHT iki yanda), hemen sağında <b>OK</b> ve <b>BACK</b>.",
              "<b>LEFT, RIGHT, OK, BACK oluğun üstüne</b> oturur: iki bacak üst yarıda (f), iki "
              "bacak alt yarıda (e). Buton bir yönde rahat oturur, öbür yönde oturmaz — zorlama, "
              "90° çevir. Bunlarda kural: <b>sol üst bacağın sütunu GPIO'ya, sağ alt bacağın "
              "sütunu GND'ye</b>.",
              "<b>UP ve DOWN oluğa oturmaz</b>, tek bir yarının içine takılır. Burada yön "
              "önemlidir: multimetreyi süreklilik (bip) konumuna al, basmadan bip veren iki "
              "bacağı bul; o iki bacak <b>aynı sütuna</b> girmeli. Ters takılırsa buton hep basılı "
              "görünür (bozulmaz, 90° çevirmen yeter).",
              "Yeşil kablolar ESP32'nin arka kenarından çıkar ve üst rayların üstünden kavis "
              "yaparak butonlara gider."],
         post=[],
         check="USB'yi tak, konsolu aç. Her basışta <code>menu: sel=&lt;n&gt; \"…\"</code> satırı. "
               "DOWN/UP seçimi değiştirir, OK girer, BACK çıkar. (Bu yolda buzzer isteğe bağlıdır; "
               "takılı değilse tık sesi yoktur.)",
         trouble="Basmadan sürekli satır akıyorsa: UP veya DOWN ters takılı (90° çevir) ya da bir "
                 "kablo GND yerine + raya gitmiş. Hiç tepki yoksa o butonun GND kablosu eksik.",
         zoom=(10, 222, 700, 236)),
    dict(n=6, title="Ekran (GMT130, 1,3\" ST7789) — butonların sağına",
         need="GMT130 ekran · 7 erkek-erkek kablo (2'si kısa)",
         pre=["USB takılı değil.",
              "Ekran (yaklaşık 27,5 × 39 mm) pinleriyle takılır ve board'un üstüne yatar. Pinler "
              "oluğun hemen arkasındaki sıraya (f) girer, gövde öne doğru yatar; böylece her "
              "pinin arkasında kablo için 4 boş delik (g, h, i, j) kalır.",
              "Ekranın pin başlığı arka yüzünden çıkıyorsa takınca yüzü yukarı bakar (istenen). "
              "Pinler ön yüzden çıkıyorsa ekran ters durur; o zaman bana yaz.",
              "Ekrandaki <b>SCL</b> ve <b>SDA</b> I²C değildir; adımlardaki pinlere bağla. Ekranda "
              "CS pini yok — bu normal.",
              "VCC ve GND hemen yanındaki <b>üst raylara</b> (3V3 ve GND) gider. Bu board'da 5V "
              "yoktur; ekrana 5 V gitme ihtimali yoktur."],
         post=["Ekran kablolarını kısa tut (15 cm'den kısa); ekran 20 MHz ile sürülür."],
         check="USB'yi tak: konsolda <code>display: init 240x240 …</code>, ekranda menü. Menüden "
               "<b>Display Test</b>: yazı düz ve soldan sağa mı, kırmızı kırmızı mı, kenarda boşluk "
               "veya çöp var mı? Not al. <b>Burada ana cihaz hazır</b>: ESP32 + ekran + butonlar, "
               "tek board'da. Sonraki aşamaların hepsi isteğe bağlıdır.",
         trouble="Ekran karanlık: BLK kablosu (a46 → h26) ve VCC (j21 → + ray). Arka ışık var ama "
                 "beyaz/gri: SCL/SDA/DC/RES yerlerini kontrol et. Renkler ters, görüntü aynalı veya "
                 "baş aşağı: kablolar doğru; ayar <code>menuconfig → STARK → Display</code> altında "
                 "(INVERT, BGR, MIRROR, SWAP). Ne gördüğünü yaz, birlikte ayarlarız.",
         zoom=(150, 222, 560, 268)),
    dict(n=7, title="Küçük board ve durum LED'i — isteğe bağlı",
         need="Küçük (400) breadboard · 5 mm LED · 330 Ω direnç · 4 erkek-erkek kablo",
         pre=["USB takılı değil.",
              "Küçük board'u büyük board'un <b>arkasına</b> koy: <b>sağ kenarları aynı hizada</b>, "
              "arada 1–2 cm boşluk. Böylece küçük board'un 1. sütunu büyük board'un 34. sütununun "
              "arkasına gelir.",
              "Küçük board'un raylarını etiketle: <b>alt (büyük board'a yakın) kırmızı (+) = 5V</b>, "
              "<b>alt mavi (−) = GND</b>. Üst rayları kullanmıyoruz."],
         post=[],
         check="USB'yi tak: LED saniyede bir yanıp söner (kalp atışı). Multimetre DC V: küçük "
               "board'un alt + rayı <b>4,6–5,2 V</b>.",
         trouble="LED hiç yanmıyorsa ters takılıdır (uzun bacak 23. sütunda olmalı) — çevir yeter.",
         zoom=(360, 14, 340, 300)),
    dict(n=8, title="Buzzer (pasif) — isteğe bağlı",
         need="Pasif buzzer · 100 Ω direnç · 2 erkek-erkek kablo · multimetre",
         pre=["Önce buzzer'ı tanı: altında yeşil devre kartı görünüyorsa <b>pasif</b>tir (doğru). "
              "Altı tamamen siyah dolgulu ve üstünde etiket varsa <b>aktif</b>tir — bu kitte "
              "çalışmaz.",
              "Multimetre Ω: iki bacak arası 8–50 Ω ise manyetik tiptir, 100 Ω seri direnç "
              "<b>şart</b>; açık devre (OL) ise piezo tiptir, direnç yine de kalsın."],
         post=[],
         check="USB'yi tak: her buton basışında tık sesi. Menüde <b>Buzzer Test</b>: "
               "<code>buzzertest: tone … Hz</code> ve ses.",
         trouble="Ses yoksa buzzer aktif tiptir veya 100 Ω ile buzzer aynı sütunda (29) değildir.",
         zoom=(480, 14, 260, 300)),
    dict(n=9, title="SD kart modülü (HW-203) — isteğe bağlı",
         need="HW-203 SD modülü · FAT32 biçimli SD kart · 3 erkek-erkek + 6 dişi-erkek kablo",
         pre=["USB takılı değil.",
              "Modülü küçük board'un <b>soluna</b>, masaya koy.",
              "Modülü tanı: üzerinde <b>AMS1117</b> yazan 3 bacaklı küçük regülatör varsa "
              "aşağıdaki gibi <b>5V</b> pinini kullan, 3V3 pinini boş bırak. Regülatör yoksa "
              "VCC'yi büyük board'un <b>üst + rayına (3V3)</b> bağla.",
              "Şekildeki pin sırası örnektir. Kendi modülündeki yazıya bak: kabloyu <b>yazısı "
              "aynı olan pine</b> tak, hedef delik değişmez.",
              "Önce ESP32'den küçük board'a üç SPI kablosu: bunlar küçük board'un <b>15, 17, 19. "
              "sütunlarında</b> bir kavşak oluşturur; SD ve RC522 aynı hatları buradan alır."],
         post=["İkinci GND pini (varsa) boş kalabilir. SD kartı modüle tak."],
         check="USB'yi tak: <code>storage: mounted sdspi total=… free=…</code>. Kartsız açılışta "
               "<code>storage: no card</code>. Menüden Storage → Write test: "
               "<code>storageapp: wtest ok bytes=…</code>.",
         trouble="Kart takılıyken <code>no card</code>: VCC doğru raya mı (AMS1117 notu), CS kablosu "
                 "j52'de mi, kart FAT32 mi?",
         zoom=(20, 14, 690, 330)),
    dict(n=10, title="NFC — RC522 — isteğe bağlı",
         need="RC522 modülü (pin başlığı lehimli) · 7 dişi-erkek kablo",
         pre=["USB takılı değil.",
              "Modülü boards'ların <b>sağına</b>, masaya koy (ESP32'nin anten ucunun yanına).",
              "RC522'nin pin başlığı genelde ayrı gelir: 8 pinlik düz başlığı modüle lehimle.",
              "<b>RC522 yalnız 3,3 V ile çalışır.</b> 3.3V pini büyük board'un üst + rayına "
              "(3V3) gider; küçük board'un 5V rayına asla.",
              "Buradaki <b>SDA</b> da I²C değildir: SPI seçme hattıdır. <b>IRQ</b> boş kalır."],
         post=[],
         check="USB'yi tak: konsolda <code>nfc: rc522 version=0x..</code> — 0x91/0x92 (orijinal) "
               "veya 0x88/0x12/0xB2 (klon) iyidir. Sonra kendi NTAG/Ultralight etiketini NFC "
               "uygulamasında okut.",
         trouble="<code>version=0x00</code> veya <code>0xFF</code>: SDA (a56), RST (a57), MISO ve "
                 "3.3V'u kontrol et; SD modülünü geçici çıkarıp dene.",
         zoom=(360, 14, 490, 486)),
    dict(n=11, title="IR alıcı — isteğe bağlı",
         need="38 kHz IR alıcı modülü (3 pinli küçük kart) · 3 erkek-erkek kablo",
         pre=["USB takılı değil.",
              "Çıplak 3 bacaklı alıcın (VS1838B) varsa filtre parçaları gerekir: bağlantısı "
              "<code>wiring.pdf</code> Şekil 12'de."],
         post=[],
         check="USB'yi tak, IR uygulamasını aç, kendi kumandanın bir tuşuna bas: ekranda bir kod "
               "görünür.",
         trouble="Kod gelmiyorsa S/+/− sırasını modülün yazısıyla karşılaştır; + küçük board'un "
                 "5V rayına gitmemiş olmalı.",
         zoom=(350, 14, 350, 240)),
    dict(n=12, title="IR verici (BC337 sürücü) — isteğe bağlı",
         need="BC337-40 transistör · IR LED · 33 Ω, 1 kΩ, 10 kΩ direnç · 2 erkek-erkek kablo",
         pre=["USB takılı değil.",
              "Bu devrede 5 V yalnız IR LED'e gider; hiçbir GPIO'ya 5 V değmez.",
              "33 Ω direnç en az 0,5 W olmalı. Elinde yalnız 1/4 W varsa 47–68 Ω kullan."],
         post=[],
         check="USB'yi tak, IR uygulamasından bir kod gönder, telefon kamerasıyla (çoğunlukla ön "
               "kamera) IR LED'e bak: gönderirken mor/beyaz yanıp söner. BC337 ve 33 Ω ısınmamalı.",
         trouble="LED hiç yanmıyorsa IR LED ters veya BC337 bacak sırası yanlış (düz yüz sana "
                 "bakarken C-B-E). Bir parça ısınıyorsa hemen USB'yi çek.",
         zoom=(350, 14, 350, 240)),
]


def stage_html(st):
    n = st["n"]
    full = g.svg_doc(scene(n), CORE_VIEW if n <= CORE_LAST else CANVAS)
    zx, zy, zw, zh = st["zoom"]
    zoom = g.svg_doc(scene(n), (zx, zy, zw, zh), cls="zoom")
    zoom_h = min(100.0, 186.0 * zh / zw)
    zoom = zoom.replace('class="zoom"', 'class="zoom" style="height:%.1fmm"' % zoom_h, 1)
    o = ['<section class="page"><h2>Aşama %d — %s</h2>' % (n, st["title"])]
    o.append('<div class="need"><b>Gerekenler:</b> %s</div>' % st["need"])
    o.append('<figure>%s<figcaption>Şekil %d.1 — Genel görünüm. Bu aşamada eklenenler canlı '
             'renkte ve kırmızı numaralı; önceki aşamalar soluk.</figcaption></figure>' % (full, n))
    steps = ['<li class="pre"><span class="n">•</span>%s</li>' % t for t in st.get("pre", [])]
    for k, e in enumerate(steps_of(n), 1):
        steps.append('<li><span class="n">%d</span>%s</li>' % (k, e["step"]))
    steps += ['<li class="pre"><span class="n">•</span>%s</li>' % t for t in st.get("post", [])]
    o.append('<figure>%s<figcaption>Şekil %d.2 — Yakın plan. Numaralar aşağıdaki adımlarla aynı.'
             '</figcaption></figure>' % (zoom, n))
    o.append('<h3>Adımlar</h3><ol class="steps">%s</ol>' % "".join(steps))
    if st.get("cmds"):
        o.append(g.CMDS)
    o.append('<div class="check"><b>Kontrol:</b> %s</div>' % st["check"])
    o.append('<div class="trouble"><b>Sorun olursa:</b> %s</div>' % st["trouble"])
    o.append("</section>")
    return "".join(o)


def master_table():
    rows = ["<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td class='cb'>☐</td></tr>"
            % (e["stage"], e["frm"], e["to"], e["kind"]) for e in ELEMENTS if e["step"]]
    return ("<table class='box'><thead><tr><th>Aşama</th><th>Nereden / parça</th><th>Nereye</th>"
            "<th>Tür</th><th>✓</th></tr></thead><tbody>%s</tbody></table>" % "".join(rows))


def build():
    o = ['<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">'
         '<title>STARK ONE — Yol B: ana cihaz tek board\'da</title><style>%s</style></head><body>'
         % g.CSS]
    o.append('<h1>STARK ONE — Yol B: ana cihaz tek board\'da</h1>')
    o.append('<p class="meta">Kart: ESP32-S3 N16R8 (DevKitC-1 pin düzeni) · Firmware: '
             '<code>scripts/build.sh --docker --kit</code> (yol A ile aynı) · Bu kılavuz kurulumun '
             '<b>ikinci yolu</b>dur: ESP32, ekran ve altı buton <b>tek büyük board\'da</b>; LED, '
             'buzzer, IR ve SPI kavşağı arkadaki küçük board\'da, SD ve RC522 masada. Yol A '
             '(<code>assembly.pdf</code>) ESP32\'yi küçük board\'a koyar. Pin haritası ve '
             'elektriksel açıklama (<code>wiring.pdf</code>) iki yolda aynıdır.<br><b>Durum:</b> bu '
             'yerleşim henüz gerçek donanımda denenmedi; ilk kurulumun aynı zamanda ilk '
             'doğrulamadır.</p>')
    o.append('<figure>%s<figcaption>Bitmiş kurulum (Aşama 12 sonu). Önde büyük board: solda oyun '
             'kolu düzeninde butonlar, ortada ekran, sağda ESP32 (USB solda). Arkada küçük board: '
             'IR, SPI kavşağı, LED, buzzer. Solda SD, sağda RC522 masada.</figcaption></figure>'
             % g.svg_doc(scene(99, fade=False), CANVAS))
    o.append('<div class="warn"><b>Dört altın kural.</b> (1) Kablo takarken veya çıkarırken USB '
             '<b>takılı olmasın</b>. (2) <b>Hiçbir GPIO\'ya 5 V bağlama</b>; 5 V yalnız küçük '
             'board\'un alt + rayındadır ve yalnız SD modülüne ve IR LED dalına gider. (3) RC522 ve '
             'ekran <b>yalnız 3V3</b>. (4) Her aşamadan sonra test et; çalışmayan aşamayı '
             'geçme.</div>')
    o.append('<h3>Aşamalar</h3><ol>%s</ol>' % "".join("<li>%s</li>" % s["title"] for s in STAGES))
    o.append('<p>Aşama 1–6 ana cihazdır; 6. aşamanın sonunda cihaz tek board\'da çalışır. Ek: tüm '
             'bağlantıların tek tablosu en sonda.</p>')
    o.append('<section class="page"><h2>Başlamadan önce</h2>')
    o.append('<h3>Breadboard nasıl çalışır?</h3>')
    o.append('<figure>%s<figcaption>Delikler içeriden metal şeritlerle gruplanmıştır. Aynı '
             'gruptaki deliklere takılan her şey birbirine bağlı olur.</figcaption></figure>'
             % g.bb_explainer())
    o.append('<p>Bu kılavuzda bir delik <b>sütun numarası + yarı</b> ile söylenir (ör. '
             '<i>20. sütun, alt yarı</i>). Parantez içindeki harf+sayı (<code>c20</code>) tam '
             'deliği verir. Küçük board\'daki delikler için adımlarda ayrıca <i>küçük board</i> '
             'yazar.</p>')
    o.append('<h3>Hangi board\'a ne takılacak</h3><table><thead><tr><th>Yer</th><th>Ne</th>'
             '</tr></thead><tbody>'
             '<tr><td><b>Büyük board (830)</b>, önde</td><td>Ana cihaz: üst raylar 3V3 + GND, '
             'alt − ray GND (alt + ray boş). Solda oyun kolu düzeninde 6 buton (1–16. sütunlar), '
             'ortada ekran (pinleri f20…f26), sağda ESP32 (42–63. sütunlar, USB solda).</td></tr>'
             '<tr><td><b>Küçük board (400)</b>, arkada, sağ kenarlar aynı hizada (isteğe bağlı)'
             '</td><td>Alt raylar 5V + GND. IR alıcı ve IR verici (1–13. sütunlar), SPI kavşağı '
             '(15-17-19), durum LED\'i (20–24), buzzer (26–29).</td></tr>'
             '<tr><td><b>Masada</b> (isteğe bağlı)</td><td>SD modülü (solda) ve RC522 (sağda): '
             'dişi-erkek kabloyla bağlanır.</td></tr>'
             '<tr><td>Kullanılmıyor</td><td>Super Mini\'ler, WROOM-32U, HW-131 ve LM2596 güç '
             'modülleri, Flying Fish sensörleri. Her şey ESP32\'nin USB\'sinden beslenir.</td></tr>'
             '</tbody></table>')
    n_mm = sum(1 for e in ELEMENTS if e["kind"] == "E-E")
    n_core = sum(1 for e in ELEMENTS if e["kind"] == "E-E" and e["stage"] <= CORE_LAST)
    n_fm = sum(1 for e in ELEMENTS if e["kind"] == "D-E")
    o.append('<h3>Kablolar</h3><ul><li><b>Erkek-erkek</b>: toplam %d adet; ana cihaz için '
             '(Aşama 1–6) yalnız %d adet.</li><li><b>Dişi-erkek</b>: yalnız SD ve RC522 için, %d '
             'adet. Dişi ucu modülün pinine geçer.</li><li>Renkler öneridir; ama şunu mutlaka uygula: '
             '<b>kırmızı = 3V3, turuncu = 5V, siyah = GND</b>.</li></ul>' % (n_mm, n_core, n_fm))
    o.append('<h3>Dirençleri tanı</h3><p>Renk halkalarını okumak zorsa multimetreyi Ω konumuna '
             'al ve ölç. 4 halkalı dirençlerde renkler:</p><table><thead><tr><th>Değer</th>'
             '<th>Halkalar</th><th>Yazıyla</th><th>Nerede</th></tr></thead><tbody>')
    for v, where, words in (("33 Ω", "IR verici (Aşama 12)", "turuncu, turuncu, siyah, altın"),
                            ("100 Ω", "Buzzer (Aşama 8)", "kahverengi, siyah, kahverengi, altın"),
                            ("330 Ω", "Durum LED'i (Aşama 7)", "turuncu, turuncu, kahverengi, altın"),
                            ("1 kΩ", "IR verici (Aşama 12)", "kahverengi, siyah, kırmızı, altın"),
                            ("10 kΩ", "IR verici (Aşama 12)", "kahverengi, siyah, turuncu, altın")):
        o.append("<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (v, g.band_cells(v), words, where))
    o.append('</tbody></table>')
    o.append('<h3>LED ve parça yönleri</h3><ul><li><b>LED</b>: uzun bacak +, kısa bacak −; '
             'gövdenin düz kenarı − tarafı.</li><li><b>Buzzer</b>: üstte + işareti veya uzun '
             'bacak +.</li><li><b>BC337</b>: yazılı düz yüz sana bakarken soldan C, B, E.</li>'
             '<li>Dirençlerin yönü yoktur.</li></ul></section>')
    for st in STAGES:
        o.append(stage_html(st))
    o.append('<section class="page"><h2>Son kontrol</h2><ul>'
             '<li>Kartı 10 dakika açık bırak: reset yok, brownout yok, hiçbir parça ısınmıyor.</li>'
             '<li>Kurulumun yukarıdan bir fotoğrafını çek.</li>'
             '<li><code>wiring.pdf</code>\'in son sayfasındaki kontrol listesini doldur ve konsol '
             'çıktısıyla birlikte sakla.</li></ul>')
    o.append('<h3>Tüm bağlantılar</h3>%s</section>' % master_table())
    o.append("</body></html>\n")
    return "".join(o)


def main():
    g.check_pins()
    out = Path(sys.argv[2]) if len(sys.argv) == 3 and sys.argv[1] == "--out" else OUT
    out.write_text(build(), encoding="utf-8")
    print("wrote %s (%d steps)" % (out, sum(1 for e in ELEMENTS if e["step"])))


if __name__ == "__main__":
    main()
