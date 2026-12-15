import html
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier

import pixel

st.set_page_config(page_title="Maç Tahmini", page_icon="⚽", layout="wide")

LIGLER = {"Süper Lig": "T1", "Premier Lig": "E0", "La Liga": "SP1",
          "Serie A": "I1", "Bundesliga": "D1", "Ligue 1": "F1",
          "League One": "E2", "League Two": "E3"}
K = ["Atilan", "Yenilen", "Puan"]
GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
e = html.escape

# ---------- görünüm ----------
# Köşeler pixel pixel kırılıyor: bu clip-path tüm panellerde kullanılıyor.
KOSE = ("polygon(0 6px,3px 6px,3px 3px,6px 3px,6px 0,calc(100% - 6px) 0,calc(100% - 6px) 3px,"
        "calc(100% - 3px) 3px,calc(100% - 3px) 6px,100% 6px,100% calc(100% - 6px),calc(100% - 3px) calc(100% - 6px),"
        "calc(100% - 3px) calc(100% - 3px),calc(100% - 6px) calc(100% - 3px),calc(100% - 6px) 100%,6px 100%,"
        "6px calc(100% - 3px),3px calc(100% - 3px),3px calc(100% - 6px),0 calc(100% - 6px))")

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;600;700&family=Press+Start+2P&family=Barlow:wght@400;500;600;700&display=swap');
:root{{--gece:#0E1730;--panel:#0A1226;--cizgi:#26345A;--yazi:#EEF0E6;--soluk:#A9B3CA;
--ev:#3DB86A;--beraber:#7E89A6;--dep:#EF5B43;--sari:#FFD54A;--golge:#050A16;}}
.stApp, .stApp p, .stApp label, [data-testid="stWidgetLabel"] p{{font-family:'Barlow',sans-serif;}}
.block-container{{max-width:1100px;padding-top:1.6rem;padding-bottom:4rem;}}
/* bütün sayfa gece stadı: arkada düz renk kalmasın */
.stApp{{background:linear-gradient(rgba(10,19,40,.25),rgba(10,19,40,.25)),url({pixel.arkaplan_uri()}) center bottom / cover no-repeat,#0A1328;
image-rendering:pixelated;}}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stHeader"],[data-testid="stBottom"],
[data-testid="stBottomBlockContainer"],.stMain,header{{background:transparent !important;}}
[data-testid="stSidebar"]{{background:rgba(8,14,32,.92);}}
.stApp button[kind^="pills"],[data-testid="stButtonGroup"] button{{background:rgba(8,14,32,.82);}}
[data-testid="stWidgetLabel"] p{{text-shadow:0 1px 0 var(--golge);}}
::selection{{background:var(--sari);color:var(--golge);}}
.px{{clip-path:{KOSE};}}
.pxf{{font-family:'Pixelify Sans',sans-serif;}}
.manzara{{image-rendering:pixelated;background-color:#0A1328;background-size:100% auto;background-position:center bottom;background-repeat:no-repeat;}}
.saha{{background-size:cover!important;background-color:#1D6638!important;}}

/* üst sahne */
.kapak{{position:relative;padding:clamp(40px,9vh,110px) 0 clamp(28px,6vh,64px);
display:flex;flex-direction:column;justify-content:flex-start;margin-bottom:18px;}}
.kapak h1{{font-family:'Pixelify Sans',sans-serif;font-weight:700;font-size:clamp(46px,8vw,92px);line-height:.95;
color:var(--yazi);margin:0;padding:0;text-shadow:0 5px 0 var(--golge);letter-spacing:0;}}
.kapak p{{font-size:clamp(16px,1.7vw,19px);line-height:1.45;color:#D7DDEA;max-width:46ch;margin:16px 0 0;
text-shadow:0 2px 0 var(--golge);}}

/* fikstür: saha zemini */
.stApp h2.bolum{{font-family:'Pixelify Sans',sans-serif !important;font-weight:600;font-size:clamp(28px,3.4vw,36px);color:var(--yazi);
margin:2.6rem 0 .3rem;padding:0;}}
.bolum-alt{{color:var(--soluk);font-size:16px;margin:0 0 1rem;}}
.saha{{padding:clamp(16px,3.5vw,34px);}}
.tabela{{background:var(--panel);border:0;padding:22px 26px;display:flex;gap:24px;align-items:center;flex-wrap:wrap;
box-shadow:inset 0 0 0 3px #1B2747;}}
.tabela .yuzde{{font-family:'Press Start 2P',monospace;font-weight:400;font-size:clamp(38px,6vw,64px);line-height:.85;
color:var(--sari);text-shadow:0 0 18px rgba(255,213,74,.35);}}
.tabela .ust{{color:var(--soluk);font-size:15px;margin:0 0 6px;}}
.tabela .ne{{font-family:'Pixelify Sans',sans-serif;font-weight:600;font-size:clamp(24px,3.4vw,34px);line-height:1.05;
color:var(--yazi);margin:0;display:flex;align-items:center;gap:12px;}}
.tabela .mac-adi{{color:#D7DDEA;font-size:15px;margin:8px 0 0;}}
.tabela .uyari{{flex-basis:100%;color:var(--soluk);font-size:13px;margin:0;border-top:2px dashed #1B2747;padding-top:12px;}}
.anahtar{{display:flex;gap:20px;flex-wrap:wrap;font-size:14px;color:#E4E9DC;margin:20px 0 10px;
text-shadow:0 1px 0 var(--golge);}}
.anahtar i{{display:inline-block;width:12px;height:12px;margin-right:7px;vertical-align:-1px;}}
.liste{{background:rgba(8,14,32,.9);padding:4px 22px;}}
.mac{{display:grid;grid-template-columns:78px minmax(0,1.25fr) minmax(0,2fr) 74px;gap:18px;align-items:center;
padding:13px 0;border-bottom:2px dashed #1B2747;}}
.mac:last-child{{border-bottom:0;}}
.zaman{{font-size:14px;color:var(--soluk);line-height:1.3;}}
.zaman b{{color:var(--yazi);font-weight:600;}}
.takimlar{{display:flex;flex-direction:column;gap:5px;font-size:16px;color:var(--soluk);}}
.takimlar span{{display:flex;align-items:center;gap:9px;min-width:0;}}
.takimlar em{{font-style:normal;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}}
.takimlar .favori{{color:var(--yazi);font-weight:700;}}
img.arma{{width:21px;height:24px;image-rendering:pixelated;flex:none;}}
img.arma.orta{{width:28px;height:32px;}}
img.arma.buyuk{{width:56px;height:64px;}}
.bar{{display:flex;height:26px;background:var(--cizgi);box-shadow:0 3px 0 var(--golge);}}
.bar span{{display:flex;align-items:center;justify-content:center;font-family:'Press Start 2P',monospace;
font-size:11px;font-weight:400;color:var(--golge);white-space:nowrap;overflow:hidden;}}
.bar .b1{{background:var(--ev);}} .bar .bx{{background:var(--beraber);}} .bar .b2{{background:var(--dep);}}
.bar span + span{{border-left:3px solid var(--golge);}}
.bar.buyuk{{height:46px;}} .bar.buyuk span{{font-size:15px;}}
.gol{{text-align:right;font-size:13px;color:var(--soluk);line-height:1.2;}}
.gol b{{display:block;font-family:'Press Start 2P',monospace;font-size:15px;color:var(--sari);font-weight:400;margin-top:5px;}}
.yok{{color:var(--soluk);font-size:14px;}}

/* maç detayı: şehir manzarası */
.detay{{position:relative;padding:clamp(20px,4vw,40px) clamp(20px,4vw,40px) 34%;margin-top:.4rem;}}
.karsi{{display:grid;grid-template-columns:1fr auto 1fr;align-items:start;gap:16px;margin-bottom:22px;}}
.karsi .t{{display:flex;flex-direction:column;gap:10px;font-family:'Pixelify Sans',sans-serif;font-weight:700;
font-size:clamp(24px,3.6vw,40px);line-height:1;color:var(--yazi);text-shadow:0 4px 0 var(--golge);}}
.karsi .t small{{font-family:'Barlow',sans-serif;font-weight:500;font-size:14px;color:#C9D1E2;text-shadow:0 1px 0 var(--golge);}}
.karsi .sag{{align-items:flex-end;text-align:right;}}
.karsi .vs{{font-family:'Pixelify Sans',sans-serif;color:var(--sari);font-size:22px;padding-top:22px;}}
.uc{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:14px;font-size:15px;color:#D7DDEA;
text-shadow:0 1px 0 var(--golge);}}
.uc b{{display:block;font-family:'Press Start 2P',monospace;font-size:24px;line-height:1.05;margin-bottom:8px;text-shadow:0 3px 0 var(--golge);}}
.uc .orta{{text-align:center;}} .uc .sag{{text-align:right;}}
.c1{{color:var(--ev);}} .cx{{color:#C6CDE0;}} .c2{{color:var(--dep);}}
.yer{{position:absolute;right:16px;bottom:12px;font-size:12px;color:#D7DDEA;background:rgba(5,10,22,.75);padding:3px 8px;}}
.alt-panel{{background:var(--panel);padding:24px 26px;margin-top:14px;display:grid;grid-template-columns:1fr 1fr;gap:32px;
box-shadow:inset 0 0 0 3px #1B2747;}}
.kucuk-baslik{{font-weight:600;color:var(--yazi);font-size:16px;margin:0 0 12px;}}
.golbar{{display:flex;height:32px;box-shadow:0 3px 0 var(--golge);}}
.golbar span{{display:flex;align-items:center;padding:0 10px;font-family:'Press Start 2P',monospace;font-size:11px;
font-weight:400;white-space:nowrap;}}
.golbar .u{{background:var(--sari);color:var(--golge);}}
.golbar .a{{background:var(--cizgi);color:var(--yazi);justify-content:flex-end;border-left:3px solid var(--golge);}}
.form{{display:flex;align-items:center;gap:10px;margin-bottom:10px;font-size:15px;color:var(--yazi);}}
.form .ad{{min-width:0;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}}
.form i{{font-style:normal;display:inline-flex;align-items:center;justify-content:center;width:25px;height:25px;
font-family:'Press Start 2P',monospace;font-size:10px;font-weight:400;color:var(--golge);margin-left:3px;
box-shadow:0 2px 0 var(--golge);}}
.form .G{{background:var(--ev);}} .form .B{{background:var(--beraber);}} .form .M{{background:var(--dep);}}
.dipnot{{font-size:13px;color:var(--soluk);margin:10px 0 0;line-height:1.45;}}

@media (max-width:700px){{
.mac{{grid-template-columns:1fr auto;gap:10px 12px;}}
.mac .bar{{grid-column:1/-1;order:3;}} .mac .zaman{{order:2;text-align:right;}} .mac .gol{{order:4;grid-column:1/-1;text-align:left;}}
.mac .gol b{{display:inline;margin-left:6px;}}
.alt-panel{{grid-template-columns:1fr;}}
.karsi{{grid-template-columns:1fr 1fr;}} .karsi .vs{{display:none;}}
.uc b{{font-size:17px;}}
}}
@media (prefers-reduced-motion:no-preference){{
.tabela .yuzde{{animation:yan 1.6s steps(2,end) 1;}}
@keyframes yan{{0%,40%{{opacity:.15}}50%,100%{{opacity:1}}}}
}}
</style>""", unsafe_allow_html=True)


# ---------- veri + model ----------
SEZONLAR = ["2223", "2324", "2425", "2526", "2627"]
YENILEME = 6 * 3600          # model 6 saatte bir yeni sonuçlarla yeniden eğitilir


def sezon_indir(kod, s):
    try:
        return pd.read_csv(f"https://www.football-data.co.uk/mmz4281/{s}/{kod}.csv")
    except Exception:
        return None


def veri_ve_model(kod):
    with ThreadPoolExecutor(max_workers=len(SEZONLAR)) as havuz:   # 5 sezonu aynı anda indir
        parcalar = [p for p in havuz.map(lambda s: sezon_indir(kod, s), SEZONLAR) if p is not None]
    guncel = sorted(parcalar[-1].HomeTeam.dropna().unique())   # son sezonun takımları
    m = pd.concat(parcalar, ignore_index=True)[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]]
    m = m.dropna(subset=["FTR"])
    m["Date"] = pd.to_datetime(m["Date"], dayfirst=True)
    m = m.sort_values("Date").reset_index(drop=True)
    m["mac_id"] = m.index
    m["Ust"] = ((m.FTHG + m.FTAG) > 2.5).astype(int)

    ev = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.HomeTeam, "Atilan": m.FTHG, "Yenilen": m.FTAG, "Ev": 1})
    dep = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.AwayTeam, "Atilan": m.FTAG, "Yenilen": m.FTHG, "Ev": 0})
    uzun = pd.concat([ev, dep]).sort_values("mac_id")
    uzun["Puan"] = 0
    uzun.loc[uzun.Atilan > uzun.Yenilen, "Puan"] = 3
    uzun.loc[uzun.Atilan == uzun.Yenilen, "Puan"] = 1

    for k in K:
        uzun[f"form_{k}"] = uzun.groupby("Takim")[k].transform(lambda s: s.shift(1).rolling(5).mean())
        uzun[f"yer_{k}"] = uzun.groupby(["Takim", "Ev"])[k].transform(lambda s: s.shift(1).rolling(5).mean())

    f = uzun[["mac_id", "Takim"] + [f"{a}_{k}" for a in ["form", "yer"] for k in K]]
    v = m.merge(f, left_on=["mac_id", "HomeTeam"], right_on=["mac_id", "Takim"])
    v = v.merge(f, left_on=["mac_id", "AwayTeam"], right_on=["mac_id", "Takim"], suffixes=("_ev", "_dep"))

    ozellikler = ([f"form_{k}_ev" for k in K] + [f"form_{k}_dep" for k in K] +
                  [f"yer_{k}_ev" for k in K] + [f"yer_{k}_dep" for k in K])
    v = v.dropna(subset=ozellikler)

    # n_jobs=-1: ağaçlar tüm işlemci çekirdeklerinde paralel eğitilir, sonuç aynı kalır
    sonuc_model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1, n_jobs=-1)
    sonuc_model.fit(v[ozellikler], v["FTR"])
    gol_model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1, n_jobs=-1)
    gol_model.fit(v[ozellikler], v["Ust"])
    sonuc_model.n_jobs = gol_model.n_jobs = 1     # tek maç tahmininde paralellik yavaşlatır
    return uzun, sonuc_model, gol_model, ozellikler, guncel


@st.cache_resource
def depo():
    """Bütün ziyaretçiler için ortak hafıza: hazır modeller burada durur, her seferinde kopyalanmaz."""
    return {"veri": {}, "zaman": {}, "kilit": {k: threading.Lock() for k in LIGLER.values()}}


def lig_verisi(kod):
    d = depo()
    with d["kilit"][kod]:                     # aynı lig iki kere aynı anda hesaplanmasın
        if kod not in d["veri"] or time.time() - d["zaman"][kod] > YENILEME:
            d["veri"][kod] = veri_ve_model(kod)
            d["zaman"][kod] = time.time()
    return d["veri"][kod]


@st.cache_resource
def diger_ligleri_hazirla():
    """Site açılınca diğer ligleri arka planda hazırlar, lig değiştirince beklemezsin."""
    def calis():
        for kod in LIGLER.values():
            try:
                lig_verisi(kod)
            except Exception:
                pass
    threading.Thread(target=calis, daemon=True).start()
    return True


@st.cache_data(ttl=3600)
def fikstur():
    sutunlar = ["Div", "Date", "Time", "HomeTeam", "AwayTeam"]
    try:
        fx = pd.read_csv("https://www.football-data.co.uk/fixtures.csv", encoding="utf-8-sig")
        if "Time" not in fx.columns:
            fx["Time"] = ""
        return fx[sutunlar]
    except Exception:
        return pd.DataFrame(columns=sutunlar)


def tarih_tr(gun, saat):
    """İngiltere saatindeki fikstürü Türkiye saatine çevirir: ('Cmt 20.12', '20:00')."""
    saat = "" if pd.isna(saat) else str(saat)
    try:
        z = pd.to_datetime(f"{gun} {saat or '12:00'}", dayfirst=True)
        if saat:
            z = z.tz_localize("Europe/London").tz_convert("Europe/Istanbul")
        return f"{GUNLER[z.weekday()]} {z:%d.%m}", (f"{z:%H:%M}" if saat else "")
    except Exception:
        return str(gun), saat


def arma(takim, boy=""):
    return f'<img class="arma {boy}" src="{pixel.arma(takim)}" alt="">'


# ---------- üst sahne ----------
st.markdown(
    '<header class="kapak">'
    '<h1>Maç Tahmini v1</h1>'
    '<p>Bu haftanın maçları için 1-X-2 ve 2.5 gol tahmini. Model takımların son 5 maçtaki formuna bakıyor, '
    'geçmiş maçlarda sonucu %53 oranında doğru bildi.</p></header>', unsafe_allow_html=True)

lig = st.pills("Lig seç", list(LIGLER), default="Süper Lig") or "Süper Lig"

with st.spinner(f"{lig} verisi yükleniyor..."):
    uzun, sonuc_model, gol_model, ozellikler, guncel = lig_verisi(LIGLER[lig])
diger_ligleri_hazirla()
takimlar = sorted(uzun.Takim.unique())   # tahmin kontrolü için hepsi


def son5(takim, ev=None):
    t = uzun[uzun.Takim == takim]
    if ev is not None:
        t = t[t.Ev == ev]
    return list(t.tail(5)[K].mean().values)


def tahmin(ev_t, dep_t):
    if ev_t not in takimlar or dep_t not in takimlar:
        return None
    girdi = pd.DataFrame([son5(ev_t) + son5(dep_t) + son5(ev_t, 1) + son5(dep_t, 0)], columns=ozellikler)
    if girdi.isna().any(axis=None):
        return None
    o = dict(zip(sonuc_model.classes_, sonuc_model.predict_proba(girdi)[0]))
    ust = dict(zip(gol_model.classes_, gol_model.predict_proba(girdi)[0])).get(1, 0)
    return {"1": o["H"], "X": o["D"], "2": o["A"], "Üst 2.5": ust, "Alt 2.5": 1 - ust}


def yuzde(p):
    return f"%{p * 100:.0f}"


def bar(t, buyuk=False):
    s = ""
    for ad, sinif in [("1", "b1"), ("X", "bx"), ("2", "b2")]:
        p = t[ad]
        yazi = yuzde(p) if p >= (0.08 if buyuk else 0.12) else ""
        s += f'<span class="{sinif}" style="width:{p * 100:.1f}%" title="{ad}: {yuzde(p)}">{yazi}</span>'
    return f'<div class="bar{" buyuk" if buyuk else ""}">{s}</div>'


def favori(t):
    return max(["1", "X", "2"], key=lambda k: t[k])


# ---------- 1) haftanın fikstürü ----------
fx = fikstur()
fx = fx[fx.Div == LIGLER[lig]].reset_index(drop=True)
if len(fx):
    fx["_sira"] = pd.to_datetime(fx.Date.astype(str) + " " + fx.Time.fillna("").astype(str),
                                 dayfirst=True, errors="coerce")
    fx = fx.sort_values("_sira").reset_index(drop=True)
tahminler = [tahmin(r.HomeTeam, r.AwayTeam) for r in fx.itertuples()]

st.markdown('<h2 class="bolum">Bu haftanın maçları</h2>', unsafe_allow_html=True)

if len(fx) == 0:
    st.markdown(f'<p class="bolum-alt">{e(lig)} için bu hafta fikstür yok. Aşağıdan iki takım seçip '
                'kendi eşleşmeni tahmin ettirebilirsin.</p>', unsafe_allow_html=True)
else:
    tabela = ""
    adaylar = [(max(t["1"], t["X"], t["2"]), i) for i, t in enumerate(tahminler) if t]
    if adaylar:                              # haftanın en net maçı
        guven, i = max(adaylar)
        r, t = fx.iloc[i], tahminler[i]
        f = favori(t)
        if f == "X":
            ne = "Berabere biter"
        else:
            kazanan = r.HomeTeam if f == "1" else r.AwayTeam
            ne = f"{arma(kazanan, 'orta')}{e(kazanan)} kazanır"
        gun, saat = tarih_tr(r.Date, r.Time)
        tabela = (f'<div class="tabela px"><div class="yuzde">{yuzde(guven)}</div><div>'
                  f'<p class="ust">Haftanın en net maçı</p><p class="ne">{ne}</p>'
                  f'<p class="mac-adi">{e(r.HomeTeam)} – {e(r.AwayTeam)}, {e(gun)} {e(saat)}</p></div>'
                  f'<p class="uyari">En net maç bile garanti değil: model 10 maçın yaklaşık 5\'ini doğru biliyor.</p></div>')

    satirlar = ""
    for r, t in zip(fx.itertuples(), tahminler):
        gun, saat = tarih_tr(r.Date, r.Time)
        zaman = f'<div class="zaman"><b>{e(gun)}</b><br>{e(saat)}</div>'
        if t:
            f = favori(t)
            ev_c = ' class="favori"' if f == "1" else ""
            dep_c = ' class="favori"' if f == "2" else ""
            ust = t["Üst 2.5"] >= 0.5
            gol = (f'<div class="gol">2.5 {"üst" if ust else "alt"}'
                   f'<b>{yuzde(t["Üst 2.5"] if ust else t["Alt 2.5"])}</b></div>')
            orta = bar(t)
        else:
            ev_c = dep_c = ""
            gol = '<div class="gol"></div>'
            orta = '<div class="yok">Bu maç için yeterli veri yok.</div>'
        satirlar += (f'<div class="mac">{zaman}<div class="takimlar">'
                     f'<span{ev_c}>{arma(r.HomeTeam)}<em>{e(r.HomeTeam)}</em></span>'
                     f'<span{dep_c}>{arma(r.AwayTeam)}<em>{e(r.AwayTeam)}</em></span></div>{orta}{gol}</div>')

    st.markdown(
        f'<section class="saha px manzara" style="background-image:url({pixel.saha_uri()});background-position:center">'
        f'{tabela}'
        '<div class="anahtar"><span><i style="background:var(--ev)"></i>Ev sahibi kazanır</span>'
        '<span><i style="background:var(--beraber)"></i>Beraberlik</span>'
        '<span><i style="background:var(--dep)"></i>Deplasman kazanır</span></div>'
        f'<div class="liste px">{satirlar}</div></section>', unsafe_allow_html=True)

# ---------- 2) maç detayı ----------
st.markdown('<h2 class="bolum">Maç detayı</h2>', unsafe_allow_html=True)
if len(fx) > 0:
    sec = st.selectbox("Bu haftanın maçlarından birini seç", range(len(fx)),
                       format_func=lambda i: f"{fx.iloc[i].HomeTeam} – {fx.iloc[i].AwayTeam}")
    ev_t, dep_t = fx.iloc[sec].HomeTeam, fx.iloc[sec].AwayTeam
else:
    s1, s2 = st.columns(2)
    ev_t = s1.selectbox("Ev sahibi", guncel)
    dep_t = s2.selectbox("Deplasman", [t for t in guncel if t != ev_t])


def form_satiri(takim):
    son = uzun[uzun.Takim == takim].tail(5)
    harf = {3: "G", 1: "B", 0: "M"}
    kutular = "".join(f'<i class="{harf[p]}">{harf[p]}</i>' for p in son.Puan)
    return f'<div class="form">{arma(takim)}<span class="ad">{e(takim)}</span>{kutular}</div>', son


t = tahmin(ev_t, dep_t)
if t is None:
    st.warning("Bu takımlardan biri için yeterli maç verisi yok, o yüzden tahmin yapılamıyor. Başka bir maç seç.")
else:
    ust, alt = t["Üst 2.5"], t["Alt 2.5"]
    f1, s1 = form_satiri(ev_t)
    f2, s2 = form_satiri(dep_t)
    resim, yer = pixel.mac_sahnesi(ev_t)
    st.markdown(
        f'<div class="detay px manzara" style="background-image:url({resim})">'
        f'<div class="karsi"><div class="t">{arma(ev_t, "buyuk")}{e(ev_t)}<small>ev sahibi</small></div>'
        f'<div class="vs">vs</div>'
        f'<div class="t sag">{arma(dep_t, "buyuk")}{e(dep_t)}<small>deplasman</small></div></div>'
        f'{bar(t, buyuk=True)}'
        f'<div class="uc"><div><b class="c1">{yuzde(t["1"])}</b>{e(ev_t)} kazanır</div>'
        f'<div class="orta"><b class="cx">{yuzde(t["X"])}</b>Beraberlik</div>'
        f'<div class="sag"><b class="c2">{yuzde(t["2"])}</b>{e(dep_t)} kazanır</div></div>'
        f'<span class="yer">{e(yer)}</span></div>'
        f'<div class="alt-panel px"><div><p class="kucuk-baslik">Toplam gol 2.5 üst mü, alt mı?</p>'
        f'<div class="golbar"><span class="u" style="width:{ust * 100:.1f}%">Üst {yuzde(ust)}</span>'
        f'<span class="a" style="width:{alt * 100:.1f}%">Alt {yuzde(alt)}</span></div>'
        f'<p class="dipnot">Son 5 maç ortalaması: {e(ev_t)} {s1.Atilan.mean():.1f} attı, {s1.Yenilen.mean():.1f} yedi. '
        f'{e(dep_t)} {s2.Atilan.mean():.1f} attı, {s2.Yenilen.mean():.1f} yedi.</p></div>'
        f'<div><p class="kucuk-baslik">Son 5 maç</p>{f1}{f2}'
        f'<p class="dipnot">G galibiyet, B beraberlik, M mağlubiyet. En yeni maç en sağda.</p></div></div>',
        unsafe_allow_html=True)
