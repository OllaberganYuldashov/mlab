import mlab
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

df = mlab.load("{dataset}")
num_cols = list(df.select_dtypes("number").columns)
cat_cols = ["{category}"]

ct = ColumnTransformer(
    [
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(sparse_output=False), cat_cols),
    ]
)
X_transformed = ct.fit_transform(df)

n_rows, n_cols = int(X_transformed.shape[0]), int(X_transformed.shape[1])
one_hot_cols = n_cols - len(num_cols)
feature_names = list(ct.get_feature_names_out())

num_part = X_transformed[:, : len(num_cols)]
max_abs_mean = float(np.abs(num_part.mean(axis=0)).max())
row_cat_sums_ok = bool(np.allclose(X_transformed[:, len(num_cols) :].sum(axis=1), 1.0))
