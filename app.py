"""Peramal Kejadian Bencana Bulanan - time series (data GDACS). Jalankan lokal:  streamlit run app.py"""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from waktu import BULAN, H_UJI, MODEL, NAMA, TERBAIK, deret, musiman, ramal, uji_model

st.set_page_config(page_title="Peramal Bencana Bulanan", page_icon="📈", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1100px;}
.kartu {border-radius: 14px; padding: 18px 22px; margin-bottom: 10px; background:#FFF4E0; border-left: 8px solid #F4A261;}
.kartu h2 {margin: 0 0 4px 0; font-size: 1.5rem;} .kartu p {margin: 0; font-size: .95rem;}
.peringatan {background:#FDECEA; border-left: 8px solid #D62828; border-radius:14px; padding:14px 20px; margin:8px 0;}
</style>""", unsafe_allow_html=True)
koma = lambda x, f="{:.1f}": f.format(x).replace(".", ",")


@st.cache_data
def muat():
    return pd.read_csv("data/bulanan.csv")


@st.cache_data(show_spinner="Menghitung ramalan...")
def hitung_ramal(jenis, model, h):
    y = deret(muat(), jenis)
    m, lo, hi, _ = ramal(y, jenis, model, h)
    return y, m, lo, hi


@st.cache_data(show_spinner="Menjalankan uji model...")
def hitung_uji(jenis):
    return uji_model(deret(muat(), jenis), jenis)


@st.cache_data
def hitung_musiman(jenis):
    dec, k, s, rata, rasio = musiman(deret(muat(), jenis))
    return k, s, rata, rasio


d = muat()
st.title("📈 Peramal Kejadian Bencana Bulanan")
st.markdown("Berapa kejadian bencana yang akan dicatat GDACS bulan-bulan ke depan, dan kapan musim ramainya? "
            "Aplikasi ini memakai *time series* pada jumlah kejadian per bulan untuk **gempa bumi, banjir, dan siklon tropis**.")
jenis_t = st.radio("Jenis bencana", list(NAMA), format_func=NAMA.get, horizontal=True)
y = deret(d, jenis_t)
st.caption(f"Data {NAMA[jenis_t]}: {y.index[0].strftime('%m/%Y')} sampai {y.index[-1].strftime('%m/%Y')} ({len(y)} bulan, rata-rata {koma(y.mean())} kejadian per bulan). Periode dipilih agar pencatatan GDACS konsisten.".replace("  ", " "))
tab1, tab2, tab3 = st.tabs(["Ramalan", "Pola musiman", "Uji model"])

with tab1:
    c1, c2 = st.columns(2)
    h = c1.select_slider("Berapa bulan ke depan?", [3, 6, 9, 12], value=12)
    pilih = c2.selectbox("Model", ["Rekomendasi (terbaik pada uji)"] + MODEL, help="Model rekomendasi adalah yang paling kecil galatnya pada data uji 24 bulan.")
    model = TERBAIK[jenis_t] if pilih.startswith("Rekomendasi") else pilih
    y, m, lo, hi = hitung_ramal(jenis_t, model, h)
    if jenis_t == "Earthquake":
        st.markdown('<div class="peringatan"><b>Perhatian:</b> deret gempa bumi hanya sampai Des 2017 karena pencatatan GDACS berubah sesudahnya. Ramalan di sini adalah <b>contoh cara kerja</b> untuk 2018, bukan perkiraan kejadian saat ini.</div>', unsafe_allow_html=True)
    puncak = m.idxmax()
    st.markdown(f'<div class="kartu"><h2>Sekitar {koma(m.sum(), "{:.0f}")} kejadian dalam {h} bulan</h2><p>Model: {model}. Bulan terramai diperkirakan {BULAN[puncak.month-1]} {puncak.year} (sekitar {koma(m.max(), "{:.0f}")} kejadian).</p></div>', unsafe_allow_html=True)
    riw = y.iloc[-60:].reset_index(); riw.columns = ["bulan", "nilai"]
    fc = pd.DataFrame({"bulan": m.index, "nilai": m.values, "bawah": lo.values, "atas": hi.values})
    band = alt.Chart(fc).mark_area(opacity=0.2, color="#E76F51").encode(x="bulan:T", y=alt.Y("bawah:Q", title="Kejadian per bulan"), y2="atas:Q")
    gr = (alt.Chart(riw).mark_line(color="#1F2933").encode(x=alt.X("bulan:T", title=None), y="nilai:Q", tooltip=[alt.Tooltip("bulan:T", format="%b %Y"), "nilai"])
          + band + alt.Chart(fc).mark_line(color="#E76F51", strokeDash=[5, 3], point=alt.OverlayMarkDef(color="#E76F51")).encode(x="bulan:T", y="nilai:Q", tooltip=[alt.Tooltip("bulan:T", format="%b %Y"), alt.Tooltip("nilai:Q", format=".1f"), alt.Tooltip("bawah:Q", format=".1f"), alt.Tooltip("atas:Q", format=".1f")]))
    st.altair_chart(gr.properties(height=330), width="stretch")
    st.caption("Garis hitam: data aktual 5 tahun terakhir. Garis oranye putus-putus: ramalan. Area oranye muda: kisaran perkiraan sekitar 80%.")
    tab = pd.DataFrame({"Bulan": [f"{BULAN[t.month-1]} {t.year}" for t in m.index], "Ramalan": m.round(1).values, "Batas bawah": lo.round(1).values, "Batas atas": hi.round(1).values})
    with st.expander("Lihat angka ramalan per bulan"):
        st.dataframe(tab, hide_index=True, width="stretch")
    if jenis_t != "Earthquake":
        st.info("Cara memakai: ramalan cocok untuk gambaran kasar beban kerja dan musim, bukan untuk meramal kejadian tertentu. Lihat tab Uji model untuk tahu seberapa besar galatnya.")

with tab2:
    k, s, rata, rasio = hitung_musiman(jenis_t)
    a, b, c = st.columns(3)
    a.metric("Kekuatan musiman", koma(k, "{:.2f}"), help="0 sampai 1. Seberapa besar variasi jumlah kejadian yang dijelaskan oleh bulan. Di atas 0,4 berarti musim cukup kuat.")
    b.metric("Rasio bulan ramai/sepi", koma(rasio, "{:.2f}"), help="Rata-rata bulan terramai dibagi rata-rata bulan tersepi. 1 berarti tidak ada bedanya.")
    c.metric("Bulan terramai", BULAN[int(rata.idxmax()) - 1])
    df_m = pd.DataFrame({"Bulan": BULAN, "Rata-rata kejadian": rata.values})
    gr = alt.Chart(df_m).mark_bar(cornerRadiusEnd=3).encode(x=alt.X("Bulan:N", sort=BULAN, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("Rata-rata kejadian:Q"),
        color=alt.condition(alt.datum["Rata-rata kejadian"] == float(rata.max()), alt.value("#E76F51"), alt.value("#9AA5B1")), tooltip=["Bulan", alt.Tooltip("Rata-rata kejadian:Q", format=".1f")]).properties(height=280)
    st.altair_chart(gr, width="stretch")
    TAF = {"Earthquake": "**Tidak ada musim gempa.** Bulan tersepi hanya sekitar 7% di bawah bulan terramai. Indeks 0,36 tampak sedang hanya karena jumlah bulanannya sangat stabil. Persiapan gempa tidak bisa dijadwalkan dengan kalender, melainkan berdasarkan lokasi.",
           "Flood": "**Musim banjir lemah.** Puncak sekitar Juni sampai Agustus, tetapi ayunan jumlah dari tahun ke tahun jauh lebih besar daripada efek musim, sehingga kalender saja tidak cukup untuk meramal banjir.",
           "Tropical Cyclone": "**Musim siklon paling jelas.** September rata-rata sekitar enam kali lebih ramai daripada April. Namun jumlah kejadian turun sejak 2021, sehingga angka musim ini mengandung ketidakpastian."}
    st.markdown(TAF[jenis_t])

with tab3:
    T, tr, te, pred = hitung_uji(jenis_t)
    st.markdown(f"Model dilatih pada data sampai {tr.index[-1].strftime('%m/%Y')} dan diuji pada **{H_UJI} bulan terakhir** yang tidak dipakai melatih ({te.index[0].strftime('%m/%Y')} sampai {te.index[-1].strftime('%m/%Y')}). Pembagiannya berurutan waktu, bukan acak.")
    dfp = pd.DataFrame({"bulan": te.index, "Aktual": te.values, **{k: v for k, v in pred.items()}}).melt("bulan", var_name="Seri", value_name="nilai")
    hist = tr.iloc[-36:].reset_index(); hist.columns = ["bulan", "nilai"]
    warna = alt.Scale(domain=["Aktual"] + MODEL, range=["#1F2933", "#9AA5B1", "#E76F51", "#3A86C8"])
    gr = (alt.Chart(hist).mark_line(color="#C9D1D9").encode(x=alt.X("bulan:T", title=None), y=alt.Y("nilai:Q", title="Kejadian per bulan"))
          + alt.Chart(dfp).mark_line().encode(x="bulan:T", y="nilai:Q", color=alt.Color("Seri:N", scale=warna, legend=alt.Legend(orient="bottom", title=None)),
                                              strokeDash=alt.condition(alt.datum.Seri == "Aktual", alt.value([0]), alt.value([5, 3])), tooltip=["Seri", alt.Tooltip("bulan:T", format="%b %Y"), alt.Tooltip("nilai:Q", format=".1f")]))
    st.altair_chart(gr.properties(height=320), width="stretch")
    st.subheader("Seberapa besar galatnya?")
    st.dataframe(T, hide_index=True, width="stretch")
    st.caption("MAE = rata-rata selisih absolut (satuan kejadian per bulan). RMSE = seperti MAE tetapi galat besar dihukum lebih berat. sMAPE = galat dalam persen; menyesatkan bila jumlah bulanan kecil (banjir, siklon), jadi pakai MAE dan RMSE. Seasonal naive = cukup menyalin nilai bulan yang sama tahun lalu, dipakai sebagai pembanding wajib.")
    baik = T.sort_values("RMSE uji").iloc[0]; naive = T[T.Model == "Seasonal naive"].iloc[0]
    bagus = (naive["RMSE uji"] - baik["RMSE uji"]) / naive["RMSE uji"] * 100
    st.markdown(f"Model terbaik pada uji: **{baik.Model}** (RMSE {koma(baik['RMSE uji'], '{:.2f}')}), "
                + (f"lebih baik {koma(bagus, '{:.0f}')}% dibanding seasonal naive." if baik.Model != "Seasonal naive" else "yaitu pembandingnya sendiri; model rumit tidak memberi tambahan."))
    st.subheader("Underfit, overfit, atau fit?")
    PENJ = {"Earthquake": "**Fit baik.** Galat uji hampir sama dengan galat latih (rasio sekitar 1 pada Holt-Winters), dan model mengalahkan pembanding sebesar 19%. Galatnya hanya sekitar 3% dari rata-rata 92 kejadian per bulan. Tetapi ini tidak berarti ramalan berguna, karena jumlah gempa memang nyaris datar sepanjang tahun.",
            "Flood": "**Belum cukup baik.** Galat uji sekitar dua kali galat latih pada semua model. Penyebabnya bukan model terlalu rumit, melainkan level banjir berubah-ubah antartahun sehingga pola lama tidak berlaku. Ketiga model hanya sedikit lebih baik dari pembanding, jadi hasilnya cukup untuk arah kasar, bukan angka tepat.",
            "Tropical Cyclone": "**Model rumit cenderung overfit.** Holt-Winters sangat cocok pada data latih tetapi kalah dari pembanding sederhana pada data uji (RMSE 1,73 melawan 1,49). Model paling sederhana, menyalin tahun lalu, justru paling baik, sehingga itulah yang direkomendasikan."}
    st.markdown(PENJ[jenis_t])
    st.markdown("**Keterbatasan:** hanya 24 bulan data uji; jumlah banjir dan siklon kecil sehingga bergejolak; pencatatan GDACS berubah antarperiode; model hanya memakai riwayat jumlah dan tidak mengetahui penyebab fisik bencana.")
