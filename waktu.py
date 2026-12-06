"""Fungsi inti deret waktu bulanan GDACS: dekomposisi, model, uji data 24 bulan."""
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")
NAMA = {"Earthquake": "Gempa bumi", "Flood": "Banjir", "Tropical Cyclone": "Siklon tropis"}
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
# urutan SARIMA hasil pencarian AIC pada data latih (lihat Evaluasi_Waktu.ipynb dan laporan 4.6)
ORDER = {"Earthquake": ((0, 1, 2), (1, 1, 1, 12)), "Flood": ((2, 1, 2), (0, 1, 1, 12)), "Tropical Cyclone": ((1, 1, 2), (0, 1, 1, 12))}
TERBAIK = {"Earthquake": "Holt-Winters", "Flood": "Holt-Winters", "Tropical Cyclone": "Seasonal naive"}
MODEL = ["Seasonal naive", "Holt-Winters", "SARIMA"]
H_UJI = 24


def deret(d, jenis):
    s = d[d.jenis == jenis].set_index("bulan").kejadian.astype(float)
    s.index = pd.PeriodIndex(s.index, freq="M").to_timestamp()
    return s


def musiman(y):
    dec = seasonal_decompose(y, model="additive", period=12)
    kuat = max(0.0, 1 - np.var(dec.resid.dropna()) / np.var((dec.seasonal + dec.resid).dropna()))
    s = dec.seasonal[:12]; s.index = s.index.month; s = s.sort_index()
    rata = y.groupby(y.index.month).mean()
    return dec, float(kuat), s, rata, float(rata.max() / rata.min())


def _naive(tr, h):
    return np.array([tr.iloc[-12 + (i % 12)] for i in range(h)])


def ramal(y, jenis, model, h, alpha=0.2):
    """Kembalikan (rata-rata, bawah, atas, residu_dalam_sampel). Interval ~80%."""
    idx = pd.period_range(y.index[-1].to_period("M") + 1, periods=h, freq="M").to_timestamp()
    if model == "Seasonal naive":
        res = (y - y.shift(12)).dropna().values
        m = np.array([y.iloc[-12 + (i % 12)] for i in range(h)])
        sd = float(np.std(res)); fit = y.shift(12)
        lo, hi = np.clip(m - 1.28 * sd, 0, None), m + 1.28 * sd
    elif model == "Holt-Winters":
        f = ExponentialSmoothing(y, seasonal="add", seasonal_periods=12, initialization_method="estimated").fit()
        m = np.clip(f.forecast(h).values, 0, None); sd = float(np.std(f.resid)); fit = f.fittedvalues
        lo, hi = np.clip(m - 1.28 * sd, 0, None), m + 1.28 * sd
    else:
        o, so = ORDER[jenis]
        f = SARIMAX(y, order=o, seasonal_order=so, enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=50)
        fc = f.get_forecast(h); m = np.clip(fc.predicted_mean.values, 0, None); ci = fc.conf_int(alpha=alpha).values
        lo, hi = np.clip(ci[:, 0], 0, None), ci[:, 1]; fit = f.fittedvalues
    return pd.Series(m, idx), pd.Series(lo, idx), pd.Series(hi, idx), fit


def smape(a, f):
    a, f = np.asarray(a, float), np.asarray(f, float)
    den = np.abs(a) + np.abs(f); den[den == 0] = 1
    return float(np.mean(2 * np.abs(a - f) / den) * 100)


def uji_model(y, jenis, h=H_UJI):
    tr, te = y.iloc[:-h], y.iloc[-h:]
    baris, pred = [], {}
    for mod in MODEL:
        m, _, _, fit = ramal(tr, jenis, mod, h)
        pred[mod] = m.values
        a = tr.iloc[13:]; ft = fit.reindex(tr.index).iloc[13:]  # lewati tahun pertama (model musiman belum terbentuk)
        baris.append({"Model": mod, "MAE uji": round(float(np.mean(np.abs(te.values - m.values))), 2),
                      "RMSE uji": round(float(np.sqrt(np.mean((te.values - m.values) ** 2))), 2),
                      "sMAPE uji (%)": round(smape(te.values, m.values), 1),
                      "RMSE latih": round(float(np.sqrt(np.mean((a.values - ft.values) ** 2))), 2)})
    T = pd.DataFrame(baris)
    T["Rasio uji/latih"] = (T["RMSE uji"] / T["RMSE latih"]).round(2)
    return T, tr, te, pred
