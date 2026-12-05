import time
import numpy as np
import yfinance as yf
from timestral import TimestralForecaster

for name in ["torch", "mistralai", "clickhouse_connect", "langfuse", "streamlit", "pandas"]:
    m = __import__(name)
    print(f"{name:20s} OK {getattr(m, '__version__', '')}")

px = yf.download("EURUSD=X", period="2y", interval="1d", progress=False)["Close"].dropna().values.ravel()
print("EURUSD points:", len(px))

for size in ["5M", "209M"]:
    t = time.time()
    model = TimestralForecaster.from_pretrained(f"mistralai/Timestral-{size}", device="cpu")
    t_load = time.time() - t
    t = time.time()
    fc = model.forecast(px[:-20], prediction_length=20)
    t_fc = time.time() - t
    med = np.asarray(fc.median).ravel()
    lo, hi = np.asarray(fc.quantile(0.1)).ravel(), np.asarray(fc.quantile(0.9)).ravel()
    real = px[-20:]
    cover = np.mean((real >= lo) & (real <= hi))
    print(f"Timestral-{size}: load {t_load:.1f}s, forecast {t_fc*1000:.0f}ms, "
          f"MAE {np.mean(np.abs(med-real)):.5f}, couverture 80% = {cover:.0%}")
print("SETUP OK")
