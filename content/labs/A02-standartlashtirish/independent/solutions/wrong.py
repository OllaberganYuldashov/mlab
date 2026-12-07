# Namunaviy noto'g'ri yechim: raqamli ustunlar standartlashtirilmagan (passthrough) va kategorial ustun tushirib qoldirilgan.
import mlab
import numpy as np
from sklearn.compose import ColumnTransformer

df = mlab.load("{dataset}")
num_cols = list(df.select_dtypes("number").columns)

ct = ColumnTransformer([("num", "passthrough", num_cols)])
X_transformed = ct.fit_transform(df)

n_rows, n_cols = int(X_transformed.shape[0]), int(X_transformed.shape[1])
one_hot_cols = 0
feature_names = list(ct.get_feature_names_out())
max_abs_mean = float(np.abs(X_transformed.mean(axis=0)).max())
row_cat_sums_ok = False
