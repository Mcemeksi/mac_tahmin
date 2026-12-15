import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier

st.title("⚽ Süper Lig Maç Tahmini")

@st.cache_data
def veri_ve_model():
    parcalar = []
    for s in ["2223", "2324", "2425", "2526", "2627"]:
        try:
            parcalar.append(pd.read_csv(f"https://www.football-data.co.uk/mmz4281/{s}/T1.csv"))
        except Exception:
            pass
    m = pd.concat(parcalar, ignore_index=True)[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]]
    m = m.dropna(subset=["FTR"])
    m["Date"] = pd.to_datetime(m["Date"], dayfirst=True)
    m = m.sort_values("Date").reset_index(drop=True)
    m["mac_id"] = m.index

    ev = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.HomeTeam, "Atilan": m.FTHG, "Yenilen": m.FTAG, "Ev": 1})
    dep = pd.DataFrame({"mac_id": m.mac_id, "Takim": m.AwayTeam, "Atilan": m.FTAG, "Yenilen": m.FTHG, "Ev": 0})
    uzun = pd.concat([ev, dep]).sort_values("mac_id")
    uzun["Puan"] = 0
    uzun.loc[uzun.Atilan > uzun.Yenilen, "Puan"] = 3
    uzun.loc[uzun.Atilan == uzun.Yenilen, "Puan"] = 1

    for k in ["Atilan", "Yenilen", "Puan"]:
        uzun[f"form_{k}"] = uzun.groupby("Takim")[k].transform(lambda s: s.shift(1).rolling(5).mean())
        uzun[f"yer_{k}"] = uzun.groupby(["Takim", "Ev"])[k].transform(lambda s: s.shift(1).rolling(5).mean())

    kol = ["mac_id", "Takim"] + [f"{a}_{k}" for a in ["form", "yer"] for k in ["Atilan", "Yenilen", "Puan"]]
    f = uzun[kol]
    v = m.merge(f, left_on=["mac_id", "HomeTeam"], right_on=["mac_id", "Takim"])
    v = v.merge(f, left_on=["mac_id", "AwayTeam"], right_on=["mac_id", "Takim"], suffixes=("_ev", "_dep"))

    ozellikler = [f"form_{k}_ev" for k in ["Atilan", "Yenilen", "Puan"]] + \
                 [f"form_{k}_dep" for k in ["Atilan", "Yenilen", "Puan"]] + \
                 [f"yer_{k}_ev" for k in ["Atilan", "Yenilen", "Puan"]] + \
                 [f"yer_{k}_dep" for k in ["Atilan", "Yenilen", "Puan"]]
    v = v.dropna(subset=ozellikler)
    model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=1)
    model.fit(v[ozellikler], v["FTR"])
    return uzun, model, ozellikler

uzun, model, ozellikler = veri_ve_model()

def son5(takim, ev=None):
    t = uzun[uzun.Takim == takim]
    if ev is not None:
        t = t[t.Ev == ev]
    return list(t.tail(5)[["Atilan", "Yenilen", "Puan"]].mean().values)

takimlar = sorted(uzun.Takim.unique())
ev_t = st.selectbox("Ev sahibi", takimlar)
dep_t = st.selectbox("Deplasman", takimlar, index=1)

if st.button("Tahmin et"):
    if ev_t == dep_t:
        st.warning("Aynı takımı iki kere seçtin 😄")
    else:
        satir = son5(ev_t) + son5(dep_t) + son5(ev_t, 1) + son5(dep_t, 0)
        o = dict(zip(model.classes_, model.predict_proba(pd.DataFrame([satir], columns=ozellikler))[0]))
        c1, c2, c3 = st.columns(3)
        c1.metric(f"{ev_t} kazanır", f"%{o['H']*100:.0f}")
        c2.metric("Beraberlik", f"%{o['D']*100:.0f}")
        c3.metric(f"{dep_t} kazanır", f"%{o['A']*100:.0f}")
