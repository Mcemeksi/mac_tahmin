"""Sitedeki pixel art çizimler: gece stadı, saha, şehir manzaraları ve takım armaları.
Hepsi kodla çiziliyor, dışarıdan resim yüklenmiyor."""
import base64
import random
from functools import lru_cache

# ---------- renkler ----------
GOK = ["#0A1328", "#0D1830", "#101D38", "#142342", "#19294C"]
SIL = "#060C1A"      # ön plan siluet
SIL2 = "#0B1630"     # arka plan siluet
ISIK = "#FFD54A"     # yanan pencere
ISIK2 = "#B8913A"    # sönük pencere
AY = "#F2E6B8"
AY2 = "#D6C793"


class Tuval:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[None] * w for _ in range(h)]

    def nokta(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def kutu(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.nokta(xx, yy, c)

    def daire(self, cx, cy, r, c, ust_yari=False, halka=False):
        for yy in range(int(cy - r) - 1, int(cy + r) + 2):
            if ust_yari and yy > cy:
                continue
            for xx in range(int(cx - r) - 1, int(cx + r) + 2):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if (r - 1 <= d < r) if halka else (d <= r):
                    self.nokta(xx, yy, c)

    def ucgen(self, x, taban_y, w, h, c):
        """Tepesi yukarıda ikizkenar üçgen. x sol kenar, taban_y alt satır."""
        for i in range(h):
            yar = (w / 2) * (1 - i / h)
            self.kutu(round(x + w / 2 - yar), taban_y - i, max(1, round(2 * yar)), 1, c)

    def uri(self):
        acik, out = {}, []
        for y in range(self.h + 1):
            satir = set()
            if y < self.h:
                row, x = self.p[y], 0
                while x < self.w:
                    c, x0 = row[x], x
                    while x < self.w and row[x] == c:
                        x += 1
                    if c:
                        satir.add((x0, x - x0, c))
            for k in list(acik):
                if k not in satir:
                    x0, w, c = k
                    y0 = acik.pop(k)
                    out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{y - y0}" fill="{c}"/>')
            for k in satir:
                acik.setdefault(k, y)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'shape-rendering="crispEdges">{"".join(out)}</svg>')
        return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# ---------- ortak parçalar ----------
def gokyuzu(t, ufuk, tohum=7):
    bant = ufuk / len(GOK)
    for i, c in enumerate(GOK):
        t.kutu(0, round(i * bant), t.w, round(bant) + 1, c)
    for i in range(1, len(GOK)):           # bantlar arasında pixel geçiş
        y = round(i * bant)
        for x in range(y % 2, t.w, 2):
            t.nokta(x, y, GOK[i - 1])
    rnd = random.Random(tohum)
    for _ in range(t.w * ufuk // 150):
        t.nokta(rnd.randrange(t.w), rnd.randrange(int(ufuk * 0.75)),
                rnd.choice(["#C9D3E8", "#7F8DAE", "#7F8DAE", "#FFF4D0"]))


def ay(t, cx, cy, r=6):
    t.daire(cx, cy, r + 2, "#1D2C52")     # hafif hale
    t.daire(cx, cy, r, AY)
    for dx, dy in [(-2, -2), (2, 1), (3, 1), (-1, 3), (1, -3)]:
        t.nokta(cx + dx, cy + dy, AY2)


def pencereler(t, x, y, w, h, oran=0.3, tohum=1, aralik=3):
    rnd = random.Random(tohum)
    for yy in range(int(y) + 1, int(y + h) - 1, aralik):
        for xx in range(int(x) + 1, int(x + w) - 1, 2):
            if rnd.random() < oran:
                t.nokta(xx, yy, ISIK if rnd.random() < 0.7 else ISIK2)


def evler(t, x0, x1, taban, tohum=3, en_yuksek=14, renk=SIL):
    rnd = random.Random(tohum)
    x = x0
    while x < x1:
        w, h = rnd.randint(5, 10), rnd.randint(5, en_yuksek)
        t.kutu(x, taban - h, w, h, renk)
        if rnd.random() < 0.5:
            t.ucgen(x - 1, taban - h - 1, w + 2, 3, renk)
        if renk == SIL:
            pencereler(t, x, taban - h, w, h, 0.25, tohum=x)
        x += w + rnd.randint(0, 2)


def tepeler(t, taban, tohum=5, yukseklik=10):
    rnd = random.Random(tohum)
    y = taban - yukseklik // 2
    for x in range(t.w):
        y = max(taban - yukseklik, min(taban - 2, y + rnd.choice([-1, 0, 0, 1])))
        t.kutu(x, y, 1, taban - y, SIL2)


def deniz(t, y0, ay_x, tohum=9):
    for y in range(y0, t.h):
        t.kutu(0, y, t.w, 1, "#0A142C" if (y - y0) % 3 else "#0C1834")
    rnd = random.Random(tohum)
    for _ in range(t.w // 3):
        t.kutu(rnd.randrange(t.w), rnd.randrange(y0 + 1, t.h), rnd.randint(2, 6), 1, "#1A2A55")
    for y in range(y0 + 1, t.h, 2):         # ayın sudaki yansıması
        w = rnd.randint(2, 7)
        t.kutu(ay_x - w // 2 + rnd.randint(-2, 2), y, w, 1, AY if rnd.random() < 0.6 else AY2)


def zemin(t, y0, renk=SIL):
    t.kutu(0, y0, t.w, t.h - y0, renk)


# ---------- sahneler ----------
def _stadyum(t, taban):
    """Yandan bakış gece stadı: tribünler, projektörler, yeşil saha."""
    w = t.w
    u = max(0, taban - 78)                 # projektörlerin tepe yüksekliği
    # projektör ışık konileri (dither)
    for px in (int(w * 0.12), int(w * 0.88)):
        for i in range(taban - u - 14):
            yar = i * 0.45
            for xx in range(int(px - yar), int(px + yar) + 1):
                if (xx + i) % 2 == 0 and i > 4:
                    t.nokta(xx, u + 10 + i, "#1F2F5A")
    # tribünler: kenarlarda yüksek, ortada alçak
    for x in range(w):
        uzak = abs(x - w / 2) / (w / 2)
        h = int(12 + 20 * uzak ** 1.6)
        t.kutu(x, taban - h, 1, h, SIL)
    rnd = random.Random(11)
    for _ in range(w * 2):                  # seyirci flaşları
        x = rnd.randrange(w)
        uzak = abs(x - w / 2) / (w / 2)
        h = int(12 + 20 * uzak ** 1.6)
        t.nokta(x, taban - rnd.randint(2, max(3, h - 2)), rnd.choice(["#2A3A66", "#2A3A66", ISIK2, "#E9EEF8"]))
    # projektör direkleri
    for px in (int(w * 0.12), int(w * 0.88)):
        t.kutu(px, u + 8, 2, taban - u - 8, SIL)
        t.kutu(px - 5, u + 4, 12, 5, SIL)
        for i in range(6):
            t.kutu(px - 4 + i * 2, u + 5, 1, 3, "#FFF1B0")
    # saha
    for i, y in enumerate(range(taban, t.h)):
        t.kutu(0, y, w, 1, "#1E6B3A" if i % 2 else "#23773F")
    t.kutu(0, taban, w, 1, "#D8E4D0")


def sahne_stadyum(w=240, h=90):
    t = Tuval(w, h)
    gokyuzu(t, h - 14, tohum=3)
    ay(t, int(w * 0.78), 36, 6)
    _stadyum(t, h - 12)
    return t


def sahne_istanbul(t):
    gokyuzu(t, 58)
    ay(t, 172, 26)
    tepeler(t, 58, yukseklik=12)
    # Galata Kulesi
    evler(t, 0, 32, 58, tohum=4, en_yuksek=12)
    t.kutu(36, 26, 9, 32, SIL)
    t.kutu(35, 31, 11, 1, SIL)
    t.ucgen(33, 25, 15, 13, SIL)
    for y in (29, 36, 43):
        for x in (38, 40, 42):
            t.nokta(x, y, ISIK)
    evler(t, 47, 92, 58, tohum=8, en_yuksek=10)
    # cami: kubbeler ve minareler
    t.kutu(100, 50, 44, 8, SIL)
    t.daire(122, 50, 11, SIL, ust_yari=True)
    t.daire(108, 52, 6, SIL, ust_yari=True)
    t.daire(136, 52, 6, SIL, ust_yari=True)
    t.kutu(121, 35, 2, 4, SIL)
    for mx, ust in ((96, 22), (147, 22), (102, 28), (141, 28)):
        t.kutu(mx, ust, 2, 58 - ust, SIL)
        t.kutu(mx - 1, ust + 8, 4, 1, SIL)
        t.ucgen(mx - 1, ust - 1, 4, 6, SIL)
        t.nokta(mx, ust + 7, ISIK)
    for x in range(102, 142, 4):
        t.nokta(x, 54, ISIK2)
    evler(t, 152, 200, 58, tohum=12, en_yuksek=9)
    deniz(t, 58, 172)


def sahne_londra(t):
    gokyuzu(t, 58)
    ay(t, 24, 26)
    # Big Ben
    t.kutu(56, 16, 10, 42, SIL)
    t.kutu(57, 11, 8, 5, SIL)
    t.ucgen(55, 10, 12, 10, SIL)
    t.kutu(60, -1, 2, 2, SIL)
    t.daire(61, 22, 3, AY)
    t.kutu(61, 20, 1, 3, SIL)
    t.kutu(61, 22, 2, 1, SIL)
    pencereler(t, 56, 28, 10, 28, 0.35, tohum=2)
    # Parlamento binası
    t.kutu(66, 40, 92, 18, SIL)
    for x in range(67, 158, 5):
        t.kutu(x, 36, 1, 4, SIL)
    pencereler(t, 66, 40, 92, 18, 0.3, tohum=5)
    t.kutu(158, 22, 14, 36, SIL)
    for x in range(158, 172, 3):
        t.kutu(x, 20, 2, 2, SIL)
    pencereler(t, 158, 24, 14, 32, 0.3, tohum=6)
    evler(t, 172, 200, 58, tohum=2, en_yuksek=12)
    deniz(t, 58, 24)


def sahne_paris(t):
    gokyuzu(t, 64)
    ay(t, 160, 26)
    evler(t, 0, 76, 64, tohum=21, en_yuksek=11)
    evler(t, 124, 200, 64, tohum=22, en_yuksek=11)
    cx, taban, boy = 100, 64, 58
    rnd = random.Random(3)
    for i in range(boy):
        y, k = taban - i, i / boy
        yar = 1 + 22 * (1 - k) ** 3
        if k < 0.2:                         # ayaklar ve kemer
            t.kutu(cx - yar, y, 5, 1, SIL)
            t.kutu(cx + yar - 5, y, 5, 1, SIL)
        else:
            t.kutu(cx - yar, y, 2 * yar, 1, SIL)
            for xx in range(int(cx - yar) + 1, int(cx + yar)):
                if rnd.random() < 0.08:
                    t.nokta(xx, y, ISIK)
        if i in (int(boy * 0.2), int(boy * 0.5)):
            t.kutu(cx - yar - 2, y, 2 * yar + 4, 2, SIL)
    t.kutu(cx, taban - boy - 5, 1, 6, SIL)
    zemin(t, 64)


def sahne_roma(t):
    gokyuzu(t, 64)
    ay(t, 30, 26)
    tepeler(t, 64, tohum=8, yukseklik=10)
    x0, x1, taban = 40, 160, 64
    for x in range(x0, x1):
        h = 30 if x < 128 else 30 - (x - 128) // 3 * 2
        t.kutu(x, taban - h, 1, h, SIL)
    for kat, y in enumerate((38, 46, 54)):  # kemerli katlar
        for x in range(x0 + 2, x1 - 2, 6):
            if taban - (30 if x < 128 else 30 - (x - 128) // 3 * 2) < y - 1:
                renk = ISIK2 if (x // 6 + kat) % 3 else ISIK
                t.kutu(x, y, 3, 5, renk)
                t.kutu(x, y, 1, 1, SIL)
                t.kutu(x + 2, y, 1, 1, SIL)
    for px in (14, 176, 188):               # çam ağaçları
        t.kutu(px, 46, 2, 18, SIL)
        t.kutu(px - 7, 42, 16, 4, SIL)
        t.kutu(px - 5, 40, 12, 2, SIL)
    zemin(t, 64)


def sahne_barselona(t):
    gokyuzu(t, 64)
    ay(t, 178, 28)
    tepeler(t, 64, tohum=13, yukseklik=16)
    t.kutu(78, 44, 46, 20, SIL)
    pencereler(t, 78, 44, 46, 20, 0.2, tohum=9)
    for x, h in ((82, 36), (90, 44), (99, 54), (108, 46), (116, 38)):
        t.kutu(x, 64 - h, 5, h, SIL)
        t.ucgen(x, 64 - h - 1, 5, 9, SIL)
        t.kutu(x + 2, 64 - h - 12, 1, 3, SIL)
        for y in range(64 - h + 3, 60, 4):
            t.nokta(x + 2, y, ISIK)
    t.kutu(142, 8, 2, 56, SIL)              # vinç: hâlâ yapılıyor
    t.kutu(122, 8, 46, 1, SIL)
    t.kutu(160, 9, 5, 3, SIL)
    t.kutu(128, 9, 1, 14, SIL)
    t.nokta(167, 7, "#EF5B43")
    evler(t, 0, 76, 64, tohum=14, en_yuksek=9)
    evler(t, 126, 200, 64, tohum=15, en_yuksek=9)
    zemin(t, 64)


def sahne_munih(t):
    gokyuzu(t, 64)
    ay(t, 34, 26)
    t.kutu(70, 38, 62, 26, SIL)
    t.ucgen(66, 38, 70, 12, SIL)
    pencereler(t, 70, 40, 62, 22, 0.25, tohum=31)
    for x in (78, 114):
        t.kutu(x, 22, 10, 42, SIL)
        t.daire(x + 5, 22, 5, SIL, ust_yari=True)
        t.kutu(x + 4, 14, 2, 3, SIL)
        for y in (28, 36, 44):
            t.kutu(x + 4, y, 2, 3, ISIK2)
    evler(t, 0, 64, 64, tohum=32, en_yuksek=12)
    evler(t, 136, 200, 64, tohum=33, en_yuksek=12)
    zemin(t, 64)


SEHIRLER = {
    "istanbul": (sahne_istanbul, "Galata Kulesi ve cami siluetleri, İstanbul"),
    "londra": (sahne_londra, "Big Ben ve Parlamento, Londra"),
    "paris": (sahne_paris, "Eyfel Kulesi, Paris"),
    "roma": (sahne_roma, "Kolezyum, Roma"),
    "barselona": (sahne_barselona, "Sagrada Família, Barselona"),
    "munih": (sahne_munih, "Frauenkirche, Münih"),
}

TAKIM_SEHIR = {
    **{t: "istanbul" for t in ["Galatasaray", "Fenerbahce", "Besiktas", "Basaksehir", "Kasimpasa",
                               "Eyupspor", "Karagumruk", "Istanbulspor", "Pendikspor", "Umraniyespor"]},
    **{t: "londra" for t in ["Arsenal", "Chelsea", "Tottenham", "West Ham", "Crystal Palace", "Fulham",
                             "Brentford", "QPR", "Millwall", "Charlton", "Leyton Orient",
                             "AFC Wimbledon", "Barnet", "Bromley"]},
    "Paris SG": "paris", "Paris FC": "paris",
    "Roma": "roma", "Lazio": "roma",
    "Barcelona": "barselona", "Espanol": "barselona",
    "Bayern Munich": "munih",
}


@lru_cache(maxsize=None)
def stadyum_uri():
    return sahne_stadyum().uri()


@lru_cache(maxsize=None)
def arkaplan_uri():
    """Bütün sayfanın arkasındaki gece stadı: üstte uzun gökyüzü, altta tribünler."""
    w, h = 240, 150
    t = Tuval(w, h)
    gokyuzu(t, h - 14, tohum=17)
    ay(t, int(w * 0.8), 22, 7)
    _stadyum(t, h - 12)
    return t.uri()


@lru_cache(maxsize=None)
def mac_sahnesi(ev_takimi):
    """Ev sahibinin şehrinden bir manzara; şehir bilinmiyorsa gece stadı."""
    sehir = TAKIM_SEHIR.get(ev_takimi)
    if sehir is None:
        return sahne_stadyum(200, 80).uri(), f"{ev_takimi} stadı, gece maçı"
    ciz, yazi = SEHIRLER[sehir]
    t = Tuval(200, 80)
    ciz(t)
    return t.uri(), yazi


@lru_cache(maxsize=None)
def saha_uri():
    """Yukarıdan bakış futbol sahası: çim şeritleri ve kireç çizgileri."""
    w, h = 160, 100
    t = Tuval(w, h)
    for x in range(w):
        t.kutu(x, 0, 1, h, "#1D6638" if (x // 10) % 2 else "#227440")
    k = "#CFE0C6"

    def cerceve(x, y, cw, ch):
        t.kutu(x, y, cw, 1, k)
        t.kutu(x, y + ch - 1, cw, 1, k)
        t.kutu(x, y, 1, ch, k)
        t.kutu(x + cw - 1, y, 1, ch, k)

    cerceve(6, 6, w - 12, h - 12)
    t.kutu(w // 2, 6, 1, h - 12, k)
    t.daire(w // 2 + 0.5, h // 2, 13, k, halka=True)
    t.kutu(w // 2 - 1, h // 2 - 1, 3, 2, k)
    for sol in (True, False):
        bx = 6 if sol else w - 6 - 24
        cerceve(bx, 28, 24, 44)
        cerceve(6 if sol else w - 6 - 9, 39, 9, 22)
        nx = 22 if sol else w - 23
        t.kutu(nx, h // 2, 2, 1, k)
        t.kutu(1 if sol else w - 6, 44, 5, 12, "#174F2C")
        cerceve(1 if sol else w - 6, 44, 5, 12)
    return t.uri()


# ---------- takım armaları ----------
ARMA_SEKLI = [
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    ".##########.",
    ".##########.",
    "..########..",
    "...######...",
    "....####....",
    ".....##.....",
]

# (ana renk, ikinci renk, desen) desen: yari = dikey ikiye bölünmüş, cizgi = dikey çizgili, bant = yatay bant
RENKLER = {
    "Galatasaray": ("#A90432", "#FDB912", "yari"), "Fenerbahce": ("#0A2B6B", "#FFED00", "cizgi"),
    "Besiktas": ("#1A1A1A", "#FFFFFF", "yari"), "Trabzonspor": ("#7B1E3A", "#3A9BD9", "cizgi"),
    "Basaksehir": ("#F46C21", "#1B2A4A", "yari"), "Goztep": ("#FFD100", "#D2001F", "yari"),
    "Samsunspor": ("#E30613", "#FFFFFF", "bant"), "Kasimpasa": ("#0B3D91", "#FFFFFF", "bant"),
    "Eyupspor": ("#6A2C91", "#FFD100", "yari"), "Antalyaspor": ("#E30613", "#FFFFFF", "cizgi"),
    "Alanyaspor": ("#F28C00", "#00843D", "yari"), "Konyaspor": ("#00843D", "#FFFFFF", "bant"),
    "Kayserispor": ("#FFD100", "#D2001F", "cizgi"), "Gaziantep": ("#D2001F", "#1A1A1A", "yari"),
    "Rizespor": ("#00843D", "#0B3D91", "cizgi"), "Genclerbirligi": ("#D2001F", "#1A1A1A", "cizgi"),
    "Karagumruk": ("#D2001F", "#1A1A1A", "cizgi"), "Kocaelispor": ("#00843D", "#1A1A1A", "cizgi"),
    "Sivasspor": ("#D2001F", "#FFFFFF", "bant"), "Hatayspor": ("#7B1E3A", "#FFFFFF", "bant"),
    "Arsenal": ("#EF0107", "#FFFFFF", "bant"), "Chelsea": ("#034694", "#FFFFFF", "bant"),
    "Liverpool": ("#C8102E", "#F6EB61", "bant"), "Man City": ("#6CABDD", "#FFFFFF", "bant"),
    "Man United": ("#DA291C", "#1A1A1A", "bant"), "Tottenham": ("#FFFFFF", "#132257", "bant"),
    "Newcastle": ("#1A1A1A", "#FFFFFF", "cizgi"), "Aston Villa": ("#670E36", "#95BFE5", "yari"),
    "Everton": ("#003399", "#FFFFFF", "bant"), "West Ham": ("#7A263A", "#1BB1E7", "yari"),
    "Brighton": ("#0057B8", "#FFFFFF", "cizgi"), "Crystal Palace": ("#1B458F", "#C4122E", "cizgi"),
    "Fulham": ("#FFFFFF", "#1A1A1A", "bant"), "Brentford": ("#E30613", "#FFFFFF", "cizgi"),
    "Wolves": ("#FDB913", "#231F20", "bant"), "Nott'm Forest": ("#DD0000", "#FFFFFF", "bant"),
    "Bournemouth": ("#DA291C", "#1A1A1A", "cizgi"), "Leeds": ("#FFFFFF", "#1D428A", "bant"),
    "Burnley": ("#6C1D45", "#99D6EA", "yari"), "Sunderland": ("#EB172B", "#FFFFFF", "cizgi"),
    "Real Madrid": ("#FFFFFF", "#FEBE10", "bant"), "Barcelona": ("#A50044", "#004D98", "cizgi"),
    "Ath Madrid": ("#CB3524", "#FFFFFF", "cizgi"), "Sevilla": ("#FFFFFF", "#D71920", "bant"),
    "Betis": ("#00954C", "#FFFFFF", "cizgi"), "Valencia": ("#FFFFFF", "#1A1A1A", "bant"),
    "Villarreal": ("#FFE667", "#005187", "bant"), "Ath Bilbao": ("#EE2523", "#FFFFFF", "cizgi"),
    "Sociedad": ("#0067B1", "#FFFFFF", "cizgi"), "Espanol": ("#007FC8", "#FFFFFF", "cizgi"),
    "Juventus": ("#1A1A1A", "#FFFFFF", "cizgi"), "Inter": ("#0068A8", "#1A1A1A", "cizgi"),
    "Milan": ("#FB090B", "#1A1A1A", "cizgi"), "Roma": ("#8E1F2F", "#F0BC42", "yari"),
    "Lazio": ("#87D8F7", "#FFFFFF", "bant"), "Napoli": ("#12A0D7", "#FFFFFF", "bant"),
    "Atalanta": ("#1E71B8", "#1A1A1A", "cizgi"), "Fiorentina": ("#482E92", "#FFFFFF", "bant"),
    "Bologna": ("#A21C26", "#1A2F48", "yari"), "Torino": ("#8A1E03", "#FFFFFF", "bant"),
    "Bayern Munich": ("#DC052D", "#FFFFFF", "bant"), "Dortmund": ("#FDE100", "#1A1A1A", "bant"),
    "Leverkusen": ("#E32221", "#1A1A1A", "yari"), "RB Leipzig": ("#FFFFFF", "#DD0741", "bant"),
    "Ein Frankfurt": ("#1A1A1A", "#E1000F", "yari"), "Stuttgart": ("#FFFFFF", "#E32219", "bant"),
    "M'gladbach": ("#FFFFFF", "#1A1A1A", "bant"), "Wolfsburg": ("#65B32E", "#FFFFFF", "bant"),
    "Werder Bremen": ("#1D9053", "#FFFFFF", "bant"), "Union Berlin": ("#EB1923", "#FFFFFF", "bant"),
    "Freiburg": ("#1A1A1A", "#E30613", "bant"), "Mainz": ("#ED1C24", "#FFFFFF", "bant"),
    "Paris SG": ("#004170", "#DA291C", "bant"), "Marseille": ("#FFFFFF", "#2FAEE0", "bant"),
    "Lyon": ("#FFFFFF", "#DA001A", "bant"), "Monaco": ("#E51B22", "#FFFFFF", "yari"),
    "Lille": ("#E01E13", "#20325F", "bant"), "Lens": ("#FFD700", "#E30613", "yari"),
    "Nice": ("#D2001F", "#1A1A1A", "cizgi"), "Rennes": ("#E13327", "#1A1A1A", "bant"),
}
YEDEK = [("#2E86DE", "#FFFFFF"), ("#C0392B", "#F1C40F"), ("#27AE60", "#FFFFFF"), ("#8E44AD", "#F5F5F5"),
         ("#E67E22", "#1A1A1A"), ("#16A085", "#F1C40F"), ("#D35400", "#FFFFFF"), ("#2C3E50", "#E74C3C")]


@lru_cache(maxsize=None)
def arma(takim):
    if takim in RENKLER:
        a, b, desen = RENKLER[takim]
    else:   # bilinmeyen takım: adından hep aynı renkler çıksın
        n = sum(ord(c) * (i + 1) for i, c in enumerate(takim))
        a, b = YEDEK[n % len(YEDEK)]
        desen = ["yari", "cizgi", "bant"][n // len(YEDEK) % 3]
    t = Tuval(14, 16)
    for y, satir in enumerate(ARMA_SEKLI):
        for x, ch in enumerate(satir):
            if ch != "#":
                continue
            if desen == "yari":
                c = a if x < 6 else b
            elif desen == "cizgi":
                c = a if (x // 2) % 2 == 0 else b
            else:
                c = b if 5 <= y <= 7 else a
            t.nokta(x + 1, y + 1, c)
    # koyu çerçeve
    for y in range(16):
        for x in range(14):
            if t.p[y][x] is None and any(
                    0 <= y + dy < 16 and 0 <= x + dx < 14 and t.p[y + dy][x + dx] not in (None, "#050A16")
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                t.p[y][x] = "#050A16"
    return t.uri()
