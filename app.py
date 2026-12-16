import html
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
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

# --- ayarlar: istersen buradan oynayabilirsin ---
DEGER_FARK = 0.10       # model bahisçiden en az 10 puan yüksekse "değer" işareti
ISARET_ISABET = 0.70    # geçmişte en az %70 tutan güven aralığına yıldız
ISARET_MIN_MAC = 15     # ... ama o aralıkta en az 15 maç olmalı, yoksa şans olabilir
e = html.escape

# ---------- görünüm ----------
# Köşeler pixel pixel kırılıyor: bu clip-path tüm panellerde kullanılıyor.
KOSE = ("polygon(0 6px,3px 6px,3px 3px,6px 3px,6px 0,calc(100% - 6px) 0,calc(100% - 6px) 3px,"
        "calc(100% - 3px) 3px,calc(100% - 3px) 6px,100% 6px,100% calc(100% - 6px),calc(100% - 3px) calc(100% - 6px),"
        "calc(100% - 3px) calc(100% - 3px),calc(100% - 6px) calc(100% - 3px),calc(100% - 6px) 100%,6px 100%,"
        "6px calc(100% - 3px),3px calc(100% - 3px),3px calc(100% - 6px),0 calc(100% - 6px))")

PIXEL_CSS = f"""<style>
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
img.bayrak{{width:27px;height:18px;image-rendering:pixelated;display:block;margin-bottom:5px;box-shadow:0 2px 0 var(--golge);}}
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

/* bahisçi, değer, yıldız */
.piyasa-satir{{display:flex;align-items:center;gap:8px;margin-top:7px;}}
.piyasa-satir small{{font-size:12px;color:var(--soluk);flex:none;width:52px;}}
.piyasa{{display:flex;height:8px;flex:1;opacity:.75;}}
.piyasa span{{height:100%;}} .piyasa .b1{{background:var(--ev);}} .piyasa .bx{{background:var(--beraber);}} .piyasa .b2{{background:var(--dep);}}
.piyasa span + span{{border-left:2px solid var(--golge);}}
.cipler{{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;}}
.cip{{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;padding:3px 8px;line-height:1.2;}}
.cip.deger{{background:#16324F;color:#8FD3FF;box-shadow:inset 0 0 0 2px #2F6A99;}}
.cip.isaret{{background:var(--sari);color:var(--golge);}}
img.yildiz{{width:14px;height:14px;image-rendering:pixelated;flex:none;}}
.cip.isaret img.yildiz{{filter:brightness(0) saturate(100%);opacity:.8;}}
.gol img.yildiz{{vertical-align:-2px;margin-right:4px;}}
/* karne */
.karne{{background:rgba(8,14,32,.92);padding:24px 26px;box-shadow:inset 0 0 0 3px #1B2747;}}
.karne .giris{{color:#D7DDEA;font-size:16px;line-height:1.5;margin:0 0 20px;max-width:75ch;}}
.karne .giris b{{color:var(--sari);font-family:'Press Start 2P',monospace;font-size:13px;font-weight:400;}}
.kovalar{{display:grid;grid-template-columns:1fr 1fr;gap:32px;}}
.kova{{display:grid;grid-template-columns:98px 1fr 62px;gap:12px;align-items:center;margin-bottom:9px;font-size:14px;color:#D7DDEA;}}
.kova .ad{{display:flex;align-items:center;gap:6px;}}
.kova .zemin{{height:22px;background:var(--cizgi);}}
.kova .dolu{{height:100%;background:var(--beraber);display:flex;align-items:center;justify-content:flex-end;padding-right:6px;
font-family:'Press Start 2P',monospace;font-size:10px;color:var(--golge);white-space:nowrap;}}
.kova.iyi .dolu{{background:var(--sari);}}
.kova .n{{color:var(--soluk);font-size:13px;text-align:right;}}
.karne details{{margin-top:18px;border-top:2px dashed #1B2747;padding-top:14px;}}
.karne summary{{cursor:pointer;color:var(--yazi);font-weight:600;font-size:15px;}}
.gecmis{{width:100%;border-collapse:collapse;margin-top:12px;font-size:14px;color:#D7DDEA;}}
.gecmis th{{text-align:left;color:var(--soluk);font-weight:600;font-size:13px;padding:6px 8px;border-bottom:2px solid #1B2747;}}
.gecmis td{{padding:7px 8px;border-bottom:1px solid #1B2747;font-variant-numeric:tabular-nums;}}
.ok{{display:inline-block;padding:2px 7px;font-size:12px;font-weight:700;color:var(--golge);}}
.ok.evet{{background:var(--ev);}} .ok.hayir{{background:var(--dep);}}
/* model vs bahisçi tablosu */
.kiyas{{background:var(--panel);padding:22px 26px;margin-top:14px;box-shadow:inset 0 0 0 3px #1B2747;}}
.kiyas table{{width:100%;border-collapse:collapse;font-size:15px;color:#D7DDEA;}}
.kiyas th{{text-align:left;color:var(--soluk);font-weight:600;font-size:13px;padding:6px 8px;border-bottom:2px solid #1B2747;}}
.kiyas td{{padding:8px;border-bottom:1px solid #1B2747;font-variant-numeric:tabular-nums;}}
.kiyas tr.var td{{color:var(--yazi);font-weight:700;}}
.arti{{color:#8FD3FF;}} .eksi{{color:var(--soluk);}}
.kiyas table, .gecmis, .kiyas tr, .gecmis tr{{border:0;background:transparent;}}
.kiyas td, .kiyas th, .gecmis td, .gecmis th{{border-top:0;border-left:0;border-right:0;}}

@media (max-width:700px){{
.mac{{grid-template-columns:1fr auto;gap:10px 12px;}}
.mac .orta-k, .mac .yok{{grid-column:1/-1;order:3;}} .mac .zaman{{order:2;text-align:right;}} .mac .gol{{order:4;grid-column:1/-1;text-align:left;}}
.mac .gol b{{display:inline;margin-left:6px;}}
.alt-panel{{grid-template-columns:1fr;}}
.karsi{{grid-template-columns:1fr 1fr;}} .karsi .vs{{display:none;}}
.uc b{{font-size:17px;}}
.kovalar{{grid-template-columns:1fr;}} .gecmis .gizle{{display:none;}}
}}
@media (prefers-reduced-motion:no-preference){{
.tabela .yuzde{{animation:yan 1.6s steps(2,end) 1;}}
@keyframes yan{{0%,40%{{opacity:.15}}50%,100%{{opacity:1}}}}
}}
</style>"""



BASIC_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp td, .stApp th{font-family:'Barlow',sans-serif;}
.block-container{max-width:1100px;padding-top:1.6rem;padding-bottom:4rem;}
.b-ust h1{font-family:'Barlow',sans-serif !important;font-weight:700;font-size:34px;margin:0;padding:0;color:#EEF0E6;}
.b-ust p{color:#A9B3CA;margin:4px 0 8px;font-size:15px;}
.stApp h2.b-lig{font-family:'Barlow',sans-serif !important;font-weight:700;font-size:24px;color:#EEF0E6;
margin:2.2rem 0 .2rem;padding:0 0 6px;border-bottom:2px solid #26345A;}
img.bayrak{width:27px;height:18px;image-rendering:pixelated;vertical-align:-1px;margin-right:10px;}
.b-karne{color:#A9B3CA;font-size:14px;margin:6px 0 10px;}
.b-kaydir{overflow-x:auto;}
table.b-tablo{width:100%;border-collapse:collapse;font-size:15px;color:#D7DDEA;min-width:720px;}
.b-tablo th{text-align:left;color:#A9B3CA;font-weight:600;font-size:13px;padding:6px 8px;border-bottom:1px solid #26345A;white-space:nowrap;}
.b-tablo td{padding:8px;border-bottom:1px solid #1B2747;font-variant-numeric:tabular-nums;white-space:nowrap;}
.b-tablo td.sayi,.b-tablo th.sayi{text-align:right;}
.b-tablo .fav{color:#FFD54A;font-weight:700;}
.b-tablo .soluk{color:#7E89A6;}
.cip{display:inline-flex;align-items:center;gap:5px;font-size:12.5px;font-weight:600;padding:2px 7px;margin-right:4px;}
.cip.deger{background:#16324F;color:#8FD3FF;}
.cip.isaret{background:#FFD54A;color:#050A16;}
img.yildiz{width:12px;height:12px;image-rendering:pixelated;vertical-align:-1px;}
.cip.isaret img.yildiz{filter:brightness(0);opacity:.8;}
.b-tablo, .b-tablo tr{border:0;background:transparent;}
.b-tablo td, .b-tablo th{border-top:0;border-left:0;border-right:0;}
</style>"""


# ---------- veri + model ----------
SEZONLAR = ["2223", "2324", "2425", "2526", "2627"]
YENILEME = 6 * 3600          # model 6 saatte bir yeni sonuçlarla yeniden eğitilir
SONUC_KOVA = ([0, .4, .5, .6, .7, 1.01], ["%40 altı", "%40-50", "%50-60", "%60-70", "%70 ve üstü"])
GOL_KOVA = ([0, .6, .7, 1.01], ["%50-60", "%60-70", "%70 ve üstü"])


def sezon_indir(kod, s):
    try:
        return pd.read_csv(f"https://www.football-data.co.uk/mmz4281/{s}/{kod}.csv")
    except Exception:
        return None


def egit(X, y):
    # n_jobs=-1: ağaçlar tüm işlemci çekirdeklerinde paralel eğitilir, sonuç aynı kalır
    m = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1, n_jobs=-1).fit(X, y)
    m.n_jobs = 1          # tek maç tahmininde paralellik yavaşlatır
    return m


def kova_tablosu(guven, tuttu, kova):
    sinir, adlar = kova
    df = pd.DataFrame({"k": pd.cut(guven, sinir, labels=adlar, right=False), "t": tuttu.astype(float)})
    g = df.groupby("k", observed=False)["t"].agg(["count", "mean"])
    return [{"ad": ad, "n": int(g.loc[ad, "count"]),
             "isabet": float(g.loc[ad, "mean"]) if g.loc[ad, "count"] else None} for ad in adlar]


def geriye_test(v, oz):
    """Dürüst test: model ilk %75'lik eski maçlarla eğitilir, son %25'i hiç görmeden tahmin eder."""
    v = v.sort_values("Date")
    kes = int(len(v) * 0.75)
    egt, test = v.iloc[:kes], v.iloc[kes:]
    sm, gm = egit(egt[oz], egt["FTR"]), egit(egt[oz], egt["Ust"])
    ps = sm.predict_proba(test[oz])
    tah = sm.classes_[ps.argmax(1)]
    guven = ps.max(1)
    tuttu = tah == test["FTR"].values
    pu = gm.predict_proba(test[oz])[:, list(gm.classes_).index(1)]
    g_guven = np.maximum(pu, 1 - pu)
    g_tuttu = (pu >= 0.5).astype(int) == test["Ust"].values
    son = test.assign(tah=tah, guven=guven, tuttu=tuttu, pu=pu)[
        ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "tah", "guven", "tuttu", "pu", "Ust"]].tail(12).iloc[::-1]
    return {"n": len(test), "bas": test["Date"].min(), "son": test["Date"].max(),
            "dogruluk": float(tuttu.mean()), "gol_dogruluk": float(g_tuttu.mean()),
            "sonuc": kova_tablosu(guven, tuttu, SONUC_KOVA), "gol": kova_tablosu(g_guven, g_tuttu, GOL_KOVA),
            "son_maclar": son}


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

    ev = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.HomeTeam, "Atilan": m.FTHG, "Yenilen": m.FTAG, "Ev": 1,
                       "Tarih": m.Date, "Rakip": m.AwayTeam})
    dep = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.AwayTeam, "Atilan": m.FTAG, "Yenilen": m.FTHG, "Ev": 0,
                        "Tarih": m.Date, "Rakip": m.HomeTeam})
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

    return {"uzun": uzun, "guncel": guncel, "oz": ozellikler, "takimlar": set(uzun.Takim),
            "sonuc": egit(v[ozellikler], v["FTR"]), "gol": egit(v[ozellikler], v["Ust"]),
            "karne": geriye_test(v, ozellikler)}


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
    try:
        fx = pd.read_csv("https://www.football-data.co.uk/fixtures.csv", encoding="utf-8-sig")
        if "Time" not in fx.columns:
            fx["Time"] = ""
        fx["_sira"] = pd.to_datetime(fx.Date.astype(str) + " " + fx.Time.fillna("").astype(str),
                                     dayfirst=True, errors="coerce")
        return fx.sort_values("_sira").reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=["Div", "Date", "Time", "HomeTeam", "AwayTeam"])


# ---------- tahmin ve analiz ----------
ADLAR = {"1": "ev sahibi", "X": "beraberlik", "2": "deplasman", "Üst 2.5": "2.5 üst", "Alt 2.5": "2.5 alt"}


def son5(L, takim, ev=None):
    t = L["uzun"][L["uzun"].Takim == takim]
    if ev is not None:
        t = t[t.Ev == ev]
    return list(t.tail(5)[K].mean().values)


def tahmin(L, ev_t, dep_t):
    if ev_t not in L["takimlar"] or dep_t not in L["takimlar"]:
        return None
    girdi = pd.DataFrame([son5(L, ev_t) + son5(L, dep_t) + son5(L, ev_t, 1) + son5(L, dep_t, 0)], columns=L["oz"])
    if girdi.isna().any(axis=None):
        return None
    o = dict(zip(L["sonuc"].classes_, L["sonuc"].predict_proba(girdi)[0]))
    ust = dict(zip(L["gol"].classes_, L["gol"].predict_proba(girdi)[0])).get(1, 0)
    return {"1": o["H"], "X": o["D"], "2": o["A"], "Üst 2.5": ust, "Alt 2.5": 1 - ust}


def oranlar(r):
    """Bahisçi oranlarını yüzdeye çevirir (bahisçinin kâr payı çıkarılmış hali)."""
    def cevir(sonlar):
        for on in ("Avg", "B365", "PS"):
            kolonlar = [on + s for s in sonlar]
            try:
                o = [float(r[k]) for k in kolonlar]
            except (KeyError, TypeError, ValueError):
                continue
            if all(x > 1 for x in o):
                ters = [1 / x for x in o]
                return [x / sum(ters) for x in ters]
        return None
    s, g = cevir(["H", "D", "A"]), cevir([">2.5", "<2.5"])
    sonuc = {}
    if s:
        sonuc.update({"1": s[0], "X": s[1], "2": s[2]})
    if g:
        sonuc.update({"Üst 2.5": g[0], "Alt 2.5": g[1]})
    return sonuc or None


def kova_bul(tablo, guven, kova):
    sinir = kova[0]
    for i, k in enumerate(tablo):
        if sinir[i] <= guven < sinir[i + 1]:
            return k
    return None


def iyi_kova(k):
    return k is not None and k["isabet"] is not None and k["n"] >= ISARET_MIN_MAC and k["isabet"] >= ISARET_ISABET


def analiz(L, r):
    t = tahmin(L, r["HomeTeam"], r["AwayTeam"])
    if not t:
        return None
    o = oranlar(r)
    f = max(["1", "X", "2"], key=lambda k: t[k])
    guven = t[f]
    ust = t["Üst 2.5"] >= 0.5
    g_guven = max(t["Üst 2.5"], t["Alt 2.5"])
    k = kova_bul(L["karne"]["sonuc"], guven, SONUC_KOVA)
    gk = kova_bul(L["karne"]["gol"], g_guven, GOL_KOVA)
    return {"t": t, "o": o, "f": f, "guven": guven, "ust": ust, "g_guven": g_guven, "kova": k,
            "isaret": k if iyi_kova(k) else None, "g_isaret": gk if iyi_kova(gk) else None,
            "degerler": [(a, t[a] - o[a]) for a in ADLAR if o and a in o and t[a] - o[a] >= DEGER_FARK]}


# ---------- küçük yardımcılar ----------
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


bayrak_ikon = f'<img class="bayrak" src="{pixel.bayrak()}" alt="Türk bayrağı">'


def arma(takim, boy=""):
    return f'<img class="arma {boy}" src="{pixel.arma(takim)}" alt="">'


def yildiz():
    return f'<img class="yildiz" src="{pixel.yildiz()}" alt="">'


def yuzde(p):
    return f"%{p * 100:.0f}"


def cipler(a):
    s = ""
    if a["isaret"]:
        k = a["isaret"]
        s += f'<span class="cip isaret">{yildiz()}geçmişte {yuzde(k["isabet"])} tuttu</span>'
    for ad, fark in a["degerler"]:
        s += f'<span class="cip deger">değer: {ADLAR[ad]} +{fark * 100:.0f}</span>'
    return s


def bar(t, buyuk=False):
    s = ""
    for ad, sinif in [("1", "b1"), ("X", "bx"), ("2", "b2")]:
        p = t[ad]
        yazi = yuzde(p) if p >= (0.08 if buyuk else 0.12) else ""
        s += f'<span class="{sinif}" style="width:{p * 100:.1f}%" title="{ad}: {yuzde(p)}">{yazi}</span>'
    return f'<div class="bar{" buyuk" if buyuk else ""}">{s}</div>'


def piyasa_bar(o):
    if not o or "1" not in o:
        return ""
    s = "".join(f'<span class="{c}" style="width:{o[a] * 100:.1f}%" title="bahisçi {a}: {yuzde(o[a])}"></span>'
                for a, c in [("1", "b1"), ("X", "bx"), ("2", "b2")])
    return (f'<div class="piyasa-satir"><small>bahisçi</small><div class="piyasa">{s}</div></div>')


def lig_fiksturu(fx, kod):
    return [r for _, r in fx[fx.Div == kod].iterrows()]


# ---------- görünüm seçimi ----------
gorunum = st.segmented_control("Görünüm", ["Pixel", "Basic"], default="Pixel") or "Pixel"
fx_hepsi = fikstur()


def pixel_sayfa():
    st.markdown(PIXEL_CSS, unsafe_allow_html=True)
    st.markdown(
        '<header class="kapak">'
        '<h1>Maç Tahmini v1</h1>'
        '<p>Bu haftanın maçları için 1-X-2 ve 2.5 gol tahmini. Model takımların son 5 maçtaki formuna bakıyor, '
        'geçmiş maçlarda sonucu %53 oranında doğru bildi.</p></header>', unsafe_allow_html=True)

    lig = st.pills("Lig seç", list(LIGLER), default="Süper Lig") or "Süper Lig"
    with st.spinner(f"{lig} verisi yükleniyor..."):
        L = lig_verisi(LIGLER[lig])
    karne = L["karne"]
    maclar = lig_fiksturu(fx_hepsi, LIGLER[lig])
    analizler = [analiz(L, r) for r in maclar]

    # ---------- 1) haftanın fikstürü ----------
    st.markdown('<h2 class="bolum">Bu haftanın maçları</h2>', unsafe_allow_html=True)
    if not maclar:
        st.markdown(f'<p class="bolum-alt">{e(lig)} için bu hafta fikstür yok. Aşağıdan iki takım seçip '
                    'kendi eşleşmeni tahmin ettirebilirsin.</p>', unsafe_allow_html=True)
    else:
        tabela = ""
        adaylar = [(a["guven"], i) for i, a in enumerate(analizler) if a]
        if adaylar:                              # haftanın en net maçı
            guven, i = max(adaylar)
            r, a = maclar[i], analizler[i]
            if a["f"] == "X":
                ne = "Berabere biter"
            else:
                kazanan = r["HomeTeam"] if a["f"] == "1" else r["AwayTeam"]
                ne = f"{arma(kazanan, 'orta')}{e(kazanan)} kazanır"
            gun, saat = tarih_tr(r["Date"], r["Time"])
            k = a["kova"]
            if k and k["n"]:
                uyari = (f'Model geçmişte {k["ad"]} güvenle verdiği {k["n"]} tahminin '
                         f'{yuzde(k["isabet"])} kadarını tuttu. Garanti değil.')
            else:
                uyari = "En net maç bile garanti değil: model 10 maçın yaklaşık 5'ini doğru biliyor."
            tabela = (f'<div class="tabela px"><div class="yuzde">{yuzde(guven)}</div><div>'
                      f'<p class="ust">Haftanın en net maçı</p><p class="ne">{ne}</p>'
                      f'<p class="mac-adi">{e(r["HomeTeam"])} – {e(r["AwayTeam"])}, {e(gun)} {e(saat)}</p>'
                      f'<div class="cipler">{cipler(a)}</div></div>'
                      f'<p class="uyari">{e(uyari)}</p></div>')

        satirlar = ""
        for r, a in zip(maclar, analizler):
            gun, saat = tarih_tr(r["Date"], r["Time"])
            zaman = f'<div class="zaman">{bayrak_ikon if LIGLER[lig] == "T1" else ""}<b>{e(gun)}</b><br>{e(saat)}</div>'
            if a:
                t = a["t"]
                ev_c = ' class="favori"' if a["f"] == "1" else ""
                dep_c = ' class="favori"' if a["f"] == "2" else ""
                gy = yildiz() if a["g_isaret"] else ""
                gol = (f'<div class="gol">2.5 {"üst" if a["ust"] else "alt"}'
                       f'<b>{gy}{yuzde(a["g_guven"])}</b></div>')
                c = cipler(a)
                orta = f'<div class="orta-k">{bar(t)}{piyasa_bar(a["o"])}{f"<div class=cipler>{c}</div>" if c else ""}</div>'
            else:
                ev_c = dep_c = ""
                gol = '<div class="gol"></div>'
                orta = '<div class="yok">Bu maç için yeterli veri yok.</div>'
            satirlar += (f'<div class="mac">{zaman}<div class="takimlar">'
                         f'<span{ev_c}>{arma(r["HomeTeam"])}<em>{e(r["HomeTeam"])}</em></span>'
                         f'<span{dep_c}>{arma(r["AwayTeam"])}<em>{e(r["AwayTeam"])}</em></span></div>{orta}{gol}</div>')

        st.markdown(
            f'<section class="saha px manzara" style="background-image:url({pixel.saha_uri()});background-position:center">'
            f'{tabela}'
            '<div class="anahtar"><span><i style="background:var(--ev)"></i>Ev sahibi kazanır</span>'
            '<span><i style="background:var(--beraber)"></i>Beraberlik</span>'
            '<span><i style="background:var(--dep)"></i>Deplasman kazanır</span>'
            '<span>İnce bar: bahisçi oranlarından çıkan yüzdeler</span></div>'
            f'<div class="liste px">{satirlar}</div></section>', unsafe_allow_html=True)

    # ---------- 2) karne: geçmişte ne kadar tuttu ----------
    st.markdown('<h2 class="bolum">Model geçmişte ne kadar tuttu?</h2>', unsafe_allow_html=True)
    st.markdown(karne_html(karne), unsafe_allow_html=True)

    # ---------- 3) maç detayı ----------
    st.markdown('<h2 class="bolum">Maç detayı</h2>', unsafe_allow_html=True)
    if maclar:
        sec = st.selectbox("Bu haftanın maçlarından birini seç", range(len(maclar)),
                           format_func=lambda i: f"{maclar[i]['HomeTeam']} – {maclar[i]['AwayTeam']}")
        r = maclar[sec]
        ev_t, dep_t, a = r["HomeTeam"], r["AwayTeam"], analizler[sec]
    else:
        s1, s2 = st.columns(2)
        ev_t = s1.selectbox("Ev sahibi", L["guncel"])
        dep_t = s2.selectbox("Deplasman", [t for t in L["guncel"] if t != ev_t])
        a = analiz(L, {"HomeTeam": ev_t, "AwayTeam": dep_t})
    mac_detayi(L, ev_t, dep_t, a)


def karne_html(karne):
    def kovalar(tablo):
        s = ""
        for k in tablo:
            if not k["n"]:
                continue
            iyi = iyi_kova(k)
            s += (f'<div class="kova{" iyi" if iyi else ""}"><span class="ad">{yildiz() if iyi else ""}{k["ad"]}</span>'
                  f'<div class="zemin"><div class="dolu" style="width:{k["isabet"] * 100:.0f}%">{yuzde(k["isabet"])}</div></div>'
                  f'<span class="n">{k["n"]} maç</span></div>')
        return s

    var_mi = any(iyi_kova(k) for k in karne["sonuc"] + karne["gol"])
    yildiz_notu = (f'{yildiz()} olan aralıklar en az {ISARET_MIN_MAC} maçta {yuzde(ISARET_ISABET)} ve üstü tuttu. '
                   'Bu haftanın maçlarından o aralığa düşenlere de yıldız koyduk.' if var_mi else
                   f'Şu an hiçbir aralık {yuzde(ISARET_ISABET)} isabeti geçmiyor, o yüzden bu hafta yıldız yok.')
    satirlar = ""
    for r in karne["son_maclar"].itertuples():
        tah = {"H": "1", "D": "X", "A": "2"}[r.tah]
        satirlar += (f'<tr><td class="gizle">{r.Date:%d.%m.%Y}</td><td>{e(r.HomeTeam)} – {e(r.AwayTeam)}</td>'
                     f'<td>{int(r.FTHG)}-{int(r.FTAG)}</td><td>{tah} ({yuzde(r.guven)})</td>'
                     f'<td><span class="ok {"evet" if r.tuttu else "hayir"}">{"tuttu" if r.tuttu else "tutmadı"}</span></td></tr>')
    return (f'<div class="karne px"><p class="giris">{karne["bas"]:%d.%m.%Y} ile {karne["son"]:%d.%m.%Y} arasındaki '
            f'{karne["n"]} maçı model hiç görmeden tahmin etti. Maç sonucunu <b>{yuzde(karne["dogruluk"])}</b>, '
            f'2.5 üst/alt\'ı <b>{yuzde(karne["gol_dogruluk"])}</b> doğru bildi. Aşağıda, tahmin yüzdesi ne kadar '
            f'yüksekken ne kadar tuttuğu var.</p>'
            f'<div class="kovalar"><div><p class="kucuk-baslik">Maç sonucu (1-X-2)</p>{kovalar(karne["sonuc"])}</div>'
            f'<div><p class="kucuk-baslik">2.5 gol üst/alt</p>{kovalar(karne["gol"])}</div></div>'
            f'<p class="dipnot">{yildiz_notu}</p>'
            f'<details><summary>Son {len(karne["son_maclar"])} test maçında tahmin ve sonuç</summary>'
            f'<table class="gecmis"><tr><th class="gizle">Tarih</th><th>Maç</th><th>Skor</th><th>Tahmin</th><th>Sonuç</th></tr>'
            f'{satirlar}</table></details></div>')


def son_maclar_yazi(son, takim):
    parca = [f'{r.Tarih:%d.%m} {e(r.Rakip)} {int(r.Atilan)}-{int(r.Yenilen)}' for r in son.itertuples()]
    return f'<b>{e(takim)}:</b> ' + ", ".join(parca)


def form_satiri(L, takim):
    son = L["uzun"][L["uzun"].Takim == takim].tail(5)
    harf = {3: "G", 1: "B", 0: "M"}
    kutular = "".join(
        f'<i class="{harf[r.Puan]}" title="{r.Tarih:%d.%m.%Y} {"evinde" if r.Ev else "deplasmanda"} '
        f'{e(r.Rakip)} ile {int(r.Atilan)}-{int(r.Yenilen)}">{harf[r.Puan]}</i>' for r in son.itertuples())
    return f'<div class="form">{arma(takim)}<span class="ad">{e(takim)}</span>{kutular}</div>', son


DEGER_CIP = '<span class="cip deger">değer</span>'


def kiyas_html(a):
    if not a["o"]:
        return ('<div class="kiyas px"><p class="kucuk-baslik">Model ve bahisçi</p>'
                '<p class="dipnot">Bu maç için bahis oranı yok.</p></div>')
    satirlar = ""
    for ad in ADLAR:
        if ad not in a["o"]:
            continue
        m, b = a["t"][ad], a["o"][ad]
        fark = m - b
        var = fark >= DEGER_FARK
        satirlar += (f'<tr class="{"var" if var else ""}"><td>{ADLAR[ad].capitalize()}</td><td>{yuzde(m)}</td><td>{yuzde(b)}</td>'
                     f'<td class="{"arti" if fark > 0 else "eksi"}">{fark * 100:+.0f}</td>'
                     f'<td>{DEGER_CIP if var else ""}</td></tr>')
    return ('<div class="kiyas px"><p class="kucuk-baslik">Model ve bahisçi yan yana</p>'
            '<table><tr><th>Sonuç</th><th>Model</th><th>Bahisçi</th><th>Fark</th><th></th></tr>'
            f'{satirlar}</table><p class="dipnot">Bahisçi yüzdesi, ortalama oranlardan kâr payı çıkarılarak '
            f'hesaplandı. Model {DEGER_FARK * 100:.0f} puan ve daha fazla yüksekse "değer" yazıyor: bahisçi bu ihtimali '
            'modelden düşük görüyor demek. Model yanılıyor da olabilir.</p></div>')


def mac_detayi(L, ev_t, dep_t, a):
    if a is None:
        st.warning("Bu takımlardan biri için yeterli maç verisi yok, o yüzden tahmin yapılamıyor. Başka bir maç seç.")
        return
    t = a["t"]
    ust, alt = t["Üst 2.5"], t["Alt 2.5"]
    f1, s1 = form_satiri(L, ev_t)
    f2, s2 = form_satiri(L, dep_t)
    resim, yer = pixel.mac_sahnesi(ev_t, turk_bayragi=L is depo()["veri"].get("T1"))
    st.markdown(
        f'<div class="detay px manzara" style="background-image:url({resim})">'
        f'<div class="karsi"><div class="t">{arma(ev_t, "buyuk")}{e(ev_t)}<small>ev sahibi</small></div>'
        f'<div class="vs">vs</div>'
        f'<div class="t sag">{arma(dep_t, "buyuk")}{e(dep_t)}<small>deplasman</small></div></div>'
        f'{bar(t, buyuk=True)}'
        f'<div class="uc"><div><b class="c1">{yuzde(t["1"])}</b>{e(ev_t)} kazanır</div>'
        f'<div class="orta"><b class="cx">{yuzde(t["X"])}</b>Beraberlik</div>'
        f'<div class="sag"><b class="c2">{yuzde(t["2"])}</b>{e(dep_t)} kazanır</div></div>'
        f'<div class="cipler">{cipler(a)}</div>'
        f'<span class="yer">{e(yer)}</span></div>'
        f'{kiyas_html(a)}'
        f'<div class="alt-panel px"><div><p class="kucuk-baslik">Toplam gol 2.5 üst mü, alt mı?</p>'
        f'<div class="golbar"><span class="u" style="width:{ust * 100:.1f}%">Üst {yuzde(ust)}</span>'
        f'<span class="a" style="width:{alt * 100:.1f}%">Alt {yuzde(alt)}</span></div>'
        f'<p class="dipnot">Son 5 maç ortalaması: {e(ev_t)} {s1.Atilan.mean():.1f} attı, {s1.Yenilen.mean():.1f} yedi. '
        f'{e(dep_t)} {s2.Atilan.mean():.1f} attı, {s2.Yenilen.mean():.1f} yedi.</p></div>'
        f'<div><p class="kucuk-baslik">Son 5 maç</p>{f1}{f2}'
        f'<p class="dipnot">G galibiyet, B beraberlik, M mağlubiyet. Soldan sağa eskiden yeniye, en yeni maç '
        f'en sağda. Sadece lig maçları sayılıyor (kupa ve Avrupa maçları yok). Kutunun üstüne gelince rakip ve '
        f'skor çıkar. Veri {L["uzun"].Tarih.max():%d.%m.%Y} tarihine kadar güncel.</p>'
        f'<p class="dipnot">{son_maclar_yazi(s1, ev_t)}<br>{son_maclar_yazi(s2, dep_t)}</p></div></div>',
        unsafe_allow_html=True)


def basic_sayfa():
    st.markdown(BASIC_CSS, unsafe_allow_html=True)
    st.markdown('<div class="b-ust"><h1>Maç Tahmini v1</h1>'
                '<p>Bu haftanın bütün maçları, lig lig. Yüzdeler modelin tahmini, "bahisçi" sütunu oranlardan '
                'çıkan yüzdeler.</p></div>', unsafe_allow_html=True)
    gosterilen = 0
    for lig, kod in LIGLER.items():
        maclar = lig_fiksturu(fx_hepsi, kod)
        if not maclar:
            continue
        gosterilen += 1
        try:
            with st.spinner(f"{lig} hazırlanıyor..."):
                L = lig_verisi(kod)
        except Exception:
            st.markdown(f'<h2 class="b-lig">{e(lig)}</h2><p class="b-karne">Bu ligin verisi şu an alınamadı.</p>',
                        unsafe_allow_html=True)
            continue
        k = L["karne"]
        iyiler = [f'{x["ad"]} ({yuzde(x["isabet"])} tuttu)' for x in k["sonuc"] if iyi_kova(x)]
        karne = (f'Geçmiş testte maç sonucunu {yuzde(k["dogruluk"])}, 2.5 üst/alt\'ı {yuzde(k["gol_dogruluk"])} '
                 f'doğru bildi ({k["n"]} maç).' + (f' Yıldızlı aralık: {", ".join(iyiler)}.' if iyiler else ""))
        satirlar = ""
        for r in maclar:
            a = analiz(L, r)
            gun, saat = tarih_tr(r["Date"], r["Time"])
            if a is None:
                satirlar += (f'<tr><td>{e(gun)} {e(saat)}</td><td>{e(r["HomeTeam"])}</td><td>{e(r["AwayTeam"])}</td>'
                             '<td colspan="6" class="soluk">yeterli veri yok</td></tr>')
                continue
            t, o = a["t"], a["o"]
            hucre = "".join(f'<td class="sayi{" fav" if a["f"] == x else ""}">{yuzde(t[x])}</td>' for x in ("1", "X", "2"))
            bahis = (" / ".join(yuzde(o[x]) for x in ("1", "X", "2")) if o and "1" in o else "–")
            gol = f'{"üst" if a["ust"] else "alt"} {yuzde(a["g_guven"])}' + (f' {yildiz()}' if a["g_isaret"] else "")
            satirlar += (f'<tr><td>{e(gun)} {e(saat)}</td><td>{e(r["HomeTeam"])}</td><td>{e(r["AwayTeam"])}</td>'
                         f'{hucre}<td class="sayi soluk">{bahis}</td><td>{gol}</td><td>{cipler(a)}</td></tr>')
        st.markdown(
            f'<h2 class="b-lig">{bayrak_ikon if kod == "T1" else ""}{e(lig)}</h2><p class="b-karne">{karne}</p><div class="b-kaydir"><table class="b-tablo">'
            '<tr><th>Tarih</th><th>Ev sahibi</th><th>Deplasman</th><th class="sayi">1</th><th class="sayi">X</th>'
            '<th class="sayi">2</th><th class="sayi">Bahisçi 1 / X / 2</th><th>2.5 gol</th><th>Not</th></tr>'
            f'{satirlar}</table></div>', unsafe_allow_html=True)
    if not gosterilen:
        st.info("Bu hafta hiçbir ligde fikstür yok. Pixel görünümde iki takım seçip tahmin ettirebilirsin.")


if gorunum == "Pixel":
    pixel_sayfa()
else:
    basic_sayfa()
diger_ligleri_hazirla()
