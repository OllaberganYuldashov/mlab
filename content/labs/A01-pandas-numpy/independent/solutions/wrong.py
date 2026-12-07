# Namunaviy noto'g'ri yechim: mediana o'rniga o'rtacha bilan to'ldirilgan va 5% NaN qo'shilgan.
import mlab
import numpy as np

df = mlab.load("{dataset}")
broken = df.copy()
size = int(len(df) * 0.05)
idx = np.random.default_rng(0).choice(len(df), size=size, replace=False)
broken.loc[idx, "{column}"] = np.nan
n_missing = int(broken["{column}"].isna().sum())

median_fill = float(broken["{column}"].mean())
filled = broken["{column}"].fillna(median_fill)

mean_before = float(df["{column}"].mean())
mean_after = float(filled.mean())
mean_diff = mean_after - mean_before
