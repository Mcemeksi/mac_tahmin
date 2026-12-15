import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier

st.set_page_config(page_title="Maç Tahmini", page_icon="⚽", layout="wide")
st.title("⚽ Maç Tahmini v1")

LIGLER = {"Süper Lig": "T1", "Premier Lig": "E0", "La Liga": "SP1",
          "Serie A": "I1", "Bundesliga": "D1", "Ligue 1": "F1",
          "League One": "E2", "League Two": "E3"}
K = ["Atilan", "Yenilen", "Puan"]

@st.cache_data
def veri_ve_model(kod):
    parcalar = []
    for s in ["2223", "2324", "2425", "2526", "2627"]:
        try:
            parcalar.append(pd.read_csv(f"https://www.football-data.co.uk/mmz4281/{s}/{kod}.csv"))
        except Exception:
            pass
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
    return uzun, sonuc_model, gol_model, ozellikler, guncel
           
    for k in K:
        uzun[f"form_{k}"] = uzun.groupby("Takim")[k].transform(lambda s: s.shift(1).rolling(5).mean())
        uzun[f"yer_{k}"] = uzun.groupby(["Takim", "Ev"])[k].transform(lambda s: s.shift(1).rolling(5).mean())

    f = uzun[["mac_id", "Takim"] + [f"{a}_{k}" for a in ["form", "yer"] for k in K]]
    v = m.merge(f, left_on=["mac_id", "HomeTeam"], right_on=["mac_id", "Takim"])
    v = v.merge(f, left_on=["mac_id", "AwayTeam"], right_on=["mac_id", "Takim"], suffixes=("_ev", "_dep"))

    ozellikler = ([f"form_{k}_ev" for k in K] + [f"form_{k}_dep" for k in K] +
                  [f"yer_{k}_ev" for k in K] + [f"yer_{k}_dep" for k in K])
    v = v.dropna(subset=ozellikler)

    sonuc_model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1)
    sonuc_model.fit(v[ozellikler], v["FTR"])
    gol_model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1)
    gol_model.fit(v[ozellikler], v["Ust"])
    return uzun, sonuc_model, gol_model, ozellikler

@st.cache_data(ttl=3600)
def fikstur():
    try:
        fx = pd.read_csv("https://www.football-data.co.uk/fixtures.csv", encoding="utf-8-sig")
        return fx[["Div", "Date", "HomeTeam", "AwayTeam"]]
    except Exception:
        return pd.DataFrame(columns=["Div", "Date", "HomeTeam", "AwayTeam"])

lig = st.selectbox("Lig", list(LIGLER))
uzun, sonuc_model, gol_model, ozellikler, guncel = veri_ve_model(LIGLER[lig])
takimlar = sorted(uzun.Takim.unique())   # tahmin kontrolü için hepsi

def son5(takim, ev=None):
    t = uzun[uzun.Takim == takim]
    if ev is not None:
        t = t[t.Ev == ev]
    return list(t.tail(5)[K].mean().values)

def tahmin(ev_t, dep_t):
    if ev_t not in takimlar or dep_t not in takimlar:
        return None   # verisi olmayan takım (yeni çıkmış vs.)
    girdi = pd.DataFrame([son5(ev_t) + son5(dep_t) + son5(ev_t, 1) + son5(dep_t, 0)], columns=ozellikler)
    if girdi.isna().any(axis=None):
        return None
    o = dict(zip(sonuc_model.classes_, sonuc_model.predict_proba(girdi)[0]))
    ust = dict(zip(gol_model.classes_, gol_model.predict_proba(girdi)[0])).get(1, 0)
    return {"1": o["H"], "X": o["D"], "2": o["A"], "Üst 2.5": ust, "Alt 2.5": 1 - ust}

# ---------- 1) haftanın fikstürü ----------
fx = fikstur()
fx = fx[fx.Div == LIGLER[lig]].reset_index(drop=True)

st.header("📅 Bu haftanın maçları")
if len(fx) == 0:
    st.info("Bu lig için bu hafta fikstür bulunamadı.")
else:
    satirlar = []
    for _, r in fx.iterrows():
        t = tahmin(r.HomeTeam, r.AwayTeam)
        satir = {"Tarih": r.Date, "Ev sahibi": r.HomeTeam, "Deplasman": r.AwayTeam}
        if t:
            satir.update({k: f"%{v*100:.0f}" for k, v in t.items()})
        satirlar.append(satir)
    st.dataframe(pd.DataFrame(satirlar), hide_index=True, use_container_width=True)

# ---------- 2) maç detayı ----------
st.header("🔍 Maç detayı")
if len(fx) > 0:
    ev_t = st.selectbox("Ev sahibi", guncel)
    dep_t = st.selectbox("Deplasman", [t for t in guncel if t != ev_t])
    st.write(f"Rakip: **{dep_t}**")
else:
    ev_t = st.selectbox("Ev sahibi", takimlar)
    dep_t = st.selectbox("Deplasman", [t for t in takimlar if t != ev_t])

t = tahmin(ev_t, dep_t)
if t is None:
    st.warning("Bu takımlardan biri için yeterli veri yok.")
else:
    st.subheader("Maç sonucu")
    c1, c2, c3 = st.columns(3)
    c1.metric(f"{ev_t} kazanır", f"%{t['1']*100:.0f}")
    c2.metric("Beraberlik", f"%{t['X']*100:.0f}")
    c3.metric(f"{dep_t} kazanır", f"%{t['2']*100:.0f}")
    st.subheader("Alt / Üst 2.5")
    a1, a2 = st.columns(2)
    a1.metric("2.5 Üst", f"%{t['Üst 2.5']*100:.0f}")
    a2.metric("2.5 Alt", f"%{t['Alt 2.5']*100:.0f}")
