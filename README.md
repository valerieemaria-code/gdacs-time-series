# Peramal Kejadian Bencana Bulanan (Time Series)

Aplikasi Streamlit untuk proyek Data Analysis GDACS 2000-2025. Teknik: Time Series (seasonal naive, Holt-Winters, SARIMA).

Jalankan lokal:
    pip install -r requirements.txt
    streamlit run app.py

Deploy (Streamlit Community Cloud):
1. Unggah folder ini ke repository GitHub (app.py, waktu.py, requirements.txt, data/, .streamlit/).
2. Buka share.streamlit.io, login dengan GitHub, klik Create app.
3. Pilih repository, branch, dan file utama app.py, lalu Deploy. URL yang muncul dikumpulkan ke tugas.

Evaluasi: lihat Evaluasi_Waktu.ipynb (uji kronologis 24 bulan, MAE/RMSE/sMAPE, galat latih vs uji, penjelasan underfit/overfit/fit).
