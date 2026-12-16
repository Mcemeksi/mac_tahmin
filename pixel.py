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


# ---------- daha fazla şehir ----------
def _palmiye(t, x, taban, boy=22):
    t.kutu(x, taban - boy, 1, boy, SIL)
    for dx, dy in ((-4, 0), (-3, -1), (-2, -1), (-1, -1), (0, -2), (1, -1), (2, -1), (3, -1), (4, 0),
                   (-5, 1), (5, 1), (-3, 1), (3, 1)):
        t.nokta(x + dx, taban - boy + dy, SIL)


def sahne_ankara(t):
    gokyuzu(t, 64)
    ay(t, 160, 24)
    for x in range(30, 170):                       # Rasattepe
        h = int(12 * (1 - ((x - 100) / 70) ** 2))
        t.kutu(x, 64 - 8 - h, 1, h + 8, SIL2)
    t.kutu(54, 52, 92, 4, SIL)                      # tören meydanı
    t.kutu(68, 36, 64, 16, SIL)                     # Anıtkabir
    t.kutu(64, 33, 72, 3, SIL)
    for x in range(71, 129, 5):                     # sütun araları
        t.kutu(x, 39, 2, 12, ISIK2)
    evler(t, 0, 50, 64, tohum=41, en_yuksek=8)
    evler(t, 150, 200, 64, tohum=42, en_yuksek=8)
    zemin(t, 64)


def sahne_izmir(t):
    gokyuzu(t, 58)
    ay(t, 30, 24)
    tepeler(t, 58, tohum=44, yukseklik=10)
    t.kutu(0, 54, 200, 4, SIL)                      # Konak meydanı
    t.kutu(94, 46, 12, 8, SIL)                      # Saat Kulesi
    t.kutu(96, 30, 8, 16, SIL)
    t.kutu(95, 27, 10, 3, SIL)
    t.daire(100, 27, 4, SIL, ust_yari=True)
    t.kutu(100, 19, 1, 5, SIL)
    t.daire(100, 34, 2.4, AY)
    t.nokta(100, 33, SIL)
    for x in (98, 101):
        t.kutu(x, 40, 1, 4, ISIK)
    for x in (62, 76, 124, 140):
        _palmiye(t, x, 54, 20)
    evler(t, 150, 200, 54, tohum=45, en_yuksek=10)
    deniz(t, 58, 30)


def sahne_karadeniz(t):
    gokyuzu(t, 62)
    ay(t, 40, 22)
    tepeler(t, 62, tohum=47, yukseklik=34)
    rnd = random.Random(48)
    for x in range(t.w):                           # yamaçtaki çay bahçeleri ve evler
        h = 12 + int(8 * abs(((x / 40) % 2) - 1))
        t.kutu(x, 62 - h, 1, h, "#08142A")
        for y in range(62 - h + 2, 62, 3):
            if (x + y) % 4 == 0:
                t.nokta(x, y, "#12301F")
        if rnd.random() < 0.06:
            t.nokta(x, 62 - rnd.randint(2, h), ISIK)
    deniz(t, 62, 40)


def sahne_konya(t):
    gokyuzu(t, 64)
    ay(t, 160, 22)
    YESIL, YESIL2 = "#1E6E55", "#175643"
    t.kutu(80, 46, 44, 18, SIL)
    t.daire(90, 46, 6, SIL, ust_yari=True)
    t.daire(116, 46, 6, SIL, ust_yari=True)
    t.kutu(98, 24, 10, 22, YESIL)                   # Yeşil Kubbe
    for x in (100, 103, 106):
        t.kutu(x, 24, 1, 22, YESIL2)
    t.ucgen(97, 23, 12, 14, YESIL)
    t.kutu(102, 6, 2, 4, ISIK2)
    t.kutu(132, 22, 2, 42, SIL)                     # minare
    t.kutu(131, 30, 4, 1, SIL)
    t.ucgen(131, 21, 4, 6, SIL)
    pencereler(t, 80, 48, 44, 14, 0.25, tohum=51)
    evler(t, 0, 76, 64, tohum=52, en_yuksek=9)
    evler(t, 140, 200, 64, tohum=53, en_yuksek=9)
    zemin(t, 64)


def sahne_antalya(t):
    gokyuzu(t, 64)
    ay(t, 170, 22)
    t.kutu(96, 20, 8, 44, SIL)                      # Yivli Minare
    for x in (97, 99, 101, 103):
        t.kutu(x, 24, 1, 36, "#1A2A55")
    t.kutu(94, 28, 12, 2, SIL)
    t.ucgen(96, 19, 8, 8, SIL)
    evler(t, 20, 90, 64, tohum=55, en_yuksek=12)
    _palmiye(t, 14, 64, 20)
    t.kutu(120, 54, 80, 6, SIL)                     # falezler
    for x in range(120, 200, 3):
        t.nokta(x, 55, ISIK2)
    deniz(t, 60, 170)
    t.kutu(0, 60, 116, 4, SIL)


def sahne_alanya(t):
    gokyuzu(t, 60)
    ay(t, 40, 22)
    for x in range(110, 200):                       # kale tepesi
        h = int(30 * ((x - 110) / 90) ** 0.6)
        t.kutu(x, 60 - h, 1, h, SIL2)
    for x in range(118, 196, 12):
        h = int(30 * ((x - 110) / 90) ** 0.6)
        t.kutu(x, 60 - h - 4, 4, 4, SIL)
    KIZIL = "#2C1418"
    t.kutu(84, 36, 26, 24, KIZIL)                   # Kızıl Kule
    for x in range(84, 110, 4):
        t.kutu(x, 33, 2, 3, KIZIL)
    for x, y in ((90, 42), (96, 42), (102, 42), (93, 50), (99, 50)):
        t.kutu(x, y, 1, 3, ISIK)
    evler(t, 0, 76, 60, tohum=57, en_yuksek=8)
    deniz(t, 60, 40)


def sahne_kayseri(t):
    gokyuzu(t, 64)
    ay(t, 40, 20)
    for x in range(t.w):                            # Erciyes
        h = int(52 * max(0, 1 - abs(x - 128) / 80) ** 1.3)
        t.kutu(x, 64 - h, 1, h, SIL2)
        for y in range(64 - h, min(64, 64 - h + max(0, h - 34))):
            if (x + y) % 2 == 0 or y < 64 - h + 4:
                t.nokta(x, y, "#9AA6C2")
    evler(t, 0, 200, 64, tohum=59, en_yuksek=9)
    zemin(t, 64)


def sahne_gaziantep(t):
    gokyuzu(t, 64)
    ay(t, 165, 22)
    for i in range(18):                             # höyük
        w = 110 - i * 3
        t.kutu(100 - w // 2, 64 - i, w, 1, SIL2)
    t.kutu(68, 34, 64, 14, SIL)                     # kale surları
    for x in range(68, 132, 4):
        t.kutu(x, 31, 2, 3, SIL)
    for x in (66, 86, 106, 126):
        t.daire(x + 3, 38, 6, SIL)
        t.kutu(x - 3, 28, 12, 4, SIL)
        t.nokta(x + 3, 36, ISIK)
    evler(t, 0, 50, 64, tohum=61, en_yuksek=9)
    evler(t, 150, 200, 64, tohum=62, en_yuksek=9)
    zemin(t, 64)


def sahne_samsun(t):
    gokyuzu(t, 58)
    ay(t, 160, 22)
    tepeler(t, 58, tohum=64, yukseklik=8)
    for i in range(8):                              # Bandırma vapuru
        t.kutu(64 + i, 50 + i, 78 - i * 2, 1, SIL)
    t.kutu(86, 42, 36, 8, SIL)
    for x in range(89, 120, 4):
        t.nokta(x, 45, ISIK)
    t.kutu(102, 28, 6, 14, "#24161A")
    t.kutu(102, 30, 6, 1, SIL)
    t.kutu(78, 22, 1, 28, SIL)
    t.kutu(132, 24, 1, 26, SIL)
    for i in range(14):
        t.nokta(78 + i, 23 + i // 2, "#26345A")
        t.nokta(132 - i, 25 + i // 2, "#26345A")
    deniz(t, 58, 160)


def sahne_kocaeli(t):
    gokyuzu(t, 60)
    ay(t, 100, 22)
    tepeler(t, 60, tohum=66, yukseklik=10)
    for kx in (58, 142):                            # Osmangazi Köprüsü kuleleri
        t.kutu(kx, 14, 4, 46, SIL)
        t.kutu(kx - 1, 22, 6, 1, SIL)
    for x in range(t.w):
        if 60 <= x <= 142:
            y = 15 + int(26 * (1 - ((x - 101) / 41) ** 2))
        else:
            y = 15 + int(abs(x - (60 if x < 60 else 142)) * 0.45)
        t.nokta(x, min(y, 43), "#9AA6C2")
        if x % 4 == 0 and y < 43:
            t.kutu(x, y + 1, 1, 43 - y, "#26345A")
    t.kutu(0, 43, 200, 2, SIL)
    for x in range(2, 200, 6):
        t.nokta(x, 42, ISIK)
    deniz(t, 60, 100)


def sahne_liverpool(t):
    gokyuzu(t, 58)
    ay(t, 170, 22)
    t.kutu(64, 30, 70, 28, SIL)                     # Royal Liver Building
    for kx in (68, 120):
        t.kutu(kx, 14, 10, 16, SIL)
        t.daire(kx + 5, 14, 4, SIL, ust_yari=True)
        t.daire(kx + 5, 22, 2.5, AY)
        t.kutu(kx + 4, 6, 3, 3, SIL)                # Liver kuşu
        t.nokta(kx + 3, 5, SIL)
    pencereler(t, 64, 30, 70, 28, 0.35, tohum=71)
    evler(t, 0, 60, 58, tohum=72, en_yuksek=14)
    evler(t, 138, 200, 58, tohum=73, en_yuksek=14)
    deniz(t, 58, 170)


def sahne_newcastle(t):
    gokyuzu(t, 58)
    ay(t, 30, 22)
    evler(t, 0, 40, 58, tohum=75, en_yuksek=16)
    evler(t, 160, 200, 58, tohum=76, en_yuksek=16)
    for x in range(44, 157):                        # Tyne Köprüsü kemeri
        y = 58 - int(38 * (1 - ((x - 100) / 56) ** 2))
        t.kutu(x, y, 1, 3, SIL)
        if x % 5 == 0 and y < 40:
            t.kutu(x, y, 1, 40 - y, "#26345A")
    t.kutu(36, 40, 128, 2, SIL)
    for kx in (36, 156):
        t.kutu(kx, 32, 8, 26, SIL)
    deniz(t, 58, 30)


def sahne_madrid(t):
    gokyuzu(t, 64)
    ay(t, 165, 22)
    t.kutu(58, 34, 84, 30, SIL)                     # Puerta de Alcalá
    t.ucgen(88, 33, 24, 8, SIL)
    for x, kemer in ((66, False), (78, True), (95, True), (112, True), (126, False)):
        if kemer:
            t.kutu(x, 46, 10, 18, ISIK2)
            t.daire(x + 5, 46, 5, ISIK2, ust_yari=True)
        else:
            t.kutu(x, 48, 6, 16, "#1A2A55")
    for x in (30, 170):                             # ağaçlar
        t.kutu(x, 48, 2, 16, SIL)
        t.daire(x + 1, 44, 7, SIL)
    zemin(t, 64)


def sahne_milano(t):
    gokyuzu(t, 64)
    ay(t, 30, 22)
    t.kutu(52, 34, 96, 30, SIL)                     # Duomo cephesi
    t.ucgen(70, 34, 60, 10, SIL)
    for x in range(52, 149, 7):
        t.kutu(x, 20 + (abs(x - 100) // 10), 2, 14, SIL)
        t.nokta(x, 19 + (abs(x - 100) // 10), SIL)
    t.kutu(99, 4, 2, 22, SIL)
    t.nokta(99, 3, ISIK)                            # Madonnina
    for x in range(58, 146, 9):
        t.kutu(x, 46, 3, 9, ISIK2)
        t.nokta(x + 1, 45, ISIK2)
    zemin(t, 64)


def sahne_torino(t):
    gokyuzu(t, 64)
    ay(t, 160, 22)
    for x in range(t.w):                            # Alpler
        h = int(16 + 10 * abs(((x / 23) % 2) - 1))
        t.kutu(x, 64 - h, 1, h, SIL2)
    t.kutu(80, 46, 40, 18, SIL)                     # Mole Antonelliana
    for i in range(18):
        w = 30 - int(26 * (i / 18) ** 0.7)
        t.kutu(100 - w // 2, 45 - i, w, 1, SIL)
    t.kutu(96, 22, 8, 6, SIL)
    for x in (98, 101):
        t.nokta(x, 24, ISIK)
    t.kutu(99, 2, 2, 20, SIL)
    pencereler(t, 80, 48, 40, 14, 0.3, tohum=81)
    evler(t, 0, 76, 64, tohum=82, en_yuksek=10)
    evler(t, 124, 200, 64, tohum=83, en_yuksek=10)
    zemin(t, 64)


def sahne_berlin(t):
    gokyuzu(t, 64)
    ay(t, 30, 22)
    t.kutu(56, 34, 88, 7, SIL)                      # Brandenburg Kapısı
    t.kutu(78, 28, 44, 6, SIL)
    t.kutu(94, 21, 12, 7, SIL)                      # dört atlı araba
    for x in (93, 96, 103, 106):
        t.kutu(x, 18, 2, 3, SIL)
    for i, x in enumerate(range(58, 140, 14)):
        t.kutu(x, 41, 5, 23, SIL)
        if x + 5 < 140:
            t.kutu(x + 5, 41, 9, 23, ISIK2 if i in (2, 3) else "#1A2A55")
    evler(t, 0, 50, 64, tohum=85, en_yuksek=12)
    evler(t, 150, 200, 64, tohum=86, en_yuksek=12)
    zemin(t, 64)


def sahne_napoli(t):
    gokyuzu(t, 62)
    ay(t, 40, 22)
    for x in range(t.w):                            # Vezüv
        h1 = 36 * (1 - abs(x - 120) / 70)
        h2 = 28 * (1 - abs(x - 158) / 50)
        h = max(0, int(max(h1, h2)))
        t.kutu(x, 62 - h, 1, h, SIL2)
    rnd = random.Random(88)
    for x in range(0, 200):                         # körfezdeki şehir ışıkları
        t.kutu(x, 58, 1, 4, SIL)
        if rnd.random() < 0.3:
            t.nokta(x, 59 + rnd.randint(0, 2), ISIK if rnd.random() < 0.6 else ISIK2)
    deniz(t, 62, 40)


def sahne_marsilya(t):
    gokyuzu(t, 62)
    ay(t, 165, 22)
    for i in range(30):                             # tepe
        w = 150 - int(i * 3.8)
        t.kutu(100 - w // 2, 62 - i, w, 1, SIL2)
    t.kutu(90, 26, 26, 8, SIL)                      # Notre-Dame de la Garde
    t.kutu(100, 10, 6, 16, SIL)
    t.nokta(102, 8, ISIK)
    t.nokta(103, 8, ISIK)
    t.nokta(102, 7, ISIK)
    for x in (93, 110):
        t.nokta(x, 29, ISIK2)
    evler(t, 0, 40, 62, tohum=91, en_yuksek=8)
    deniz(t, 62, 165)


SEHIRLER = {   # (çizim, yazı, zeminin y'si: bayrak direği buraya oturur)
    "istanbul": (sahne_istanbul, "Galata Kulesi ve cami siluetleri, İstanbul", 58),
    "londra": (sahne_londra, "Big Ben ve Parlamento, Londra", 58),
    "paris": (sahne_paris, "Eyfel Kulesi, Paris", 64),
    "roma": (sahne_roma, "Kolezyum, Roma", 64),
    "barselona": (sahne_barselona, "Sagrada Família, Barselona", 64),
    "munih": (sahne_munih, "Frauenkirche, Münih", 64),
    "ankara": (sahne_ankara, "Anıtkabir, Ankara", 64),
    "izmir": (sahne_izmir, "Saat Kulesi ve Konak, İzmir", 54),
    "karadeniz": (sahne_karadeniz, "Karadeniz yamaçları", 62),
    "konya": (sahne_konya, "Mevlana Türbesi, Konya", 64),
    "antalya": (sahne_antalya, "Yivli Minare ve falezler, Antalya", 60),
    "alanya": (sahne_alanya, "Kızıl Kule, Alanya", 60),
    "kayseri": (sahne_kayseri, "Erciyes Dağı, Kayseri", 64),
    "gaziantep": (sahne_gaziantep, "Gaziantep Kalesi", 64),
    "samsun": (sahne_samsun, "Bandırma Vapuru, Samsun", 58),
    "kocaeli": (sahne_kocaeli, "Osmangazi Köprüsü, Kocaeli", 60),
    "liverpool": (sahne_liverpool, "Royal Liver Building, Liverpool", 58),
    "newcastle": (sahne_newcastle, "Tyne Köprüsü, Newcastle", 58),
    "madrid": (sahne_madrid, "Puerta de Alcalá, Madrid", 64),
    "milano": (sahne_milano, "Duomo, Milano", 64),
    "torino": (sahne_torino, "Mole Antonelliana, Torino", 64),
    "berlin": (sahne_berlin, "Brandenburg Kapısı, Berlin", 64),
    "napoli": (sahne_napoli, "Vezüv Yanardağı, Napoli", 62),
    "marsilya": (sahne_marsilya, "Notre-Dame de la Garde, Marsilya", 62),
}

TAKIM_SEHIR = {
    **{t: "istanbul" for t in ["Galatasaray", "Fenerbahce", "Besiktas", "Basaksehir", "Kasimpasa",
                               "Eyupspor", "Karagumruk", "Istanbulspor", "Pendikspor", "Umraniyespor"]},
    **{t: "londra" for t in ["Arsenal", "Chelsea", "Tottenham", "West Ham", "Crystal Palace", "Fulham",
                             "Brentford", "QPR", "Millwall", "Charlton", "Leyton Orient",
                             "AFC Wimbledon", "Barnet", "Bromley"]},
    **{t: "ankara" for t in ["Genclerbirligi", "Ankaragucu", "Keciorengucu"]},
    **{t: "izmir" for t in ["Goztep", "Karsiyaka", "Altay", "Bucaspor"]},
    **{t: "karadeniz" for t in ["Trabzonspor", "Rizespor", "Giresunspor"]},
    **{t: "liverpool" for t in ["Liverpool", "Everton", "Tranmere"]},
    **{t: "madrid" for t in ["Real Madrid", "Ath Madrid", "Getafe", "Vallecano", "Leganes"]},
    **{t: "milano" for t in ["Milan", "Inter"]},
    **{t: "torino" for t in ["Juventus", "Torino"]},
    **{t: "berlin" for t in ["Union Berlin", "Hertha"]},
    "Konyaspor": "konya", "Antalyaspor": "antalya", "Alanyaspor": "alanya", "Kayserispor": "kayseri",
    "Gaziantep": "gaziantep", "Samsunspor": "samsun", "Kocaelispor": "kocaeli",
    "Newcastle": "newcastle", "Napoli": "napoli", "Marseille": "marsilya",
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


def bayrak_ciz(t, x, y):
    """18x12 pixel Türk bayrağı, sol üst köşesi (x, y)."""
    KIRMIZI, BEYAZ = "#E30A17", "#FFFFFF"
    t.kutu(x, y, 18, 12, KIRMIZI)
    for yy in range(12):
        for xx in range(18):
            dis = ((xx + .5 - 6.2) ** 2 + (yy + .5 - 6) ** 2) ** .5 <= 3.9
            ic = ((xx + .5 - 7.3) ** 2 + (yy + .5 - 6) ** 2) ** .5 <= 3.1
            if dis and not ic:
                t.nokta(x + xx, y + yy, BEYAZ)
    for dx, dy in ((10, 5), (11, 5), (12, 5), (11, 4), (11, 6), (10, 7), (12, 7), (11, 5)):   # yıldız
        t.nokta(x + dx, y + dy, BEYAZ)


def direkli_bayrak(t, taban):
    t.kutu(5, 26, 1, taban - 26, "#C9D3E8")      # gönder
    t.nokta(5, 25, ISIK)
    bayrak_ciz(t, 6, 27)


@lru_cache(maxsize=None)
def bayrak():
    t = Tuval(18, 12)
    bayrak_ciz(t, 0, 0)
    return t.uri()


@lru_cache(maxsize=None)
def mac_sahnesi(ev_takimi, turk_bayragi=False):
    """Ev sahibinin şehrinden bir manzara; şehir bilinmiyorsa gece stadı. Süper Lig'de direkte Türk bayrağı."""
    sehir = TAKIM_SEHIR.get(ev_takimi)
    if sehir is None:
        t, yazi = sahne_stadyum(200, 80), f"{ev_takimi} stadı, gece maçı"
        taban = 68
    else:
        ciz, yazi, taban = SEHIRLER[sehir]
        t = Tuval(200, 80)
        ciz(t)
    if turk_bayragi:
        direkli_bayrak(t, taban)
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


@lru_cache(maxsize=None)
def yildiz():
    """Küçük pixel yıldız: geçmişte çok tutan güven aralığını işaretler."""
    desen = ["...#...", "..###..", "#######", ".#####.", "..###..", ".##.##.", "##...##"]
    t = Tuval(7, 7)
    for y, satir in enumerate(desen):
        for x, ch in enumerate(satir):
            if ch == "#":
                t.nokta(x, y, ISIK)
    return t.uri()
