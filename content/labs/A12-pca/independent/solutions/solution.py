import time

import mlab
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("digits")
X = df.drop(columns=["digit"])
y = df["digit"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size={test_size}, random_state={seed}, stratify=y
)

rows = []
for nc in (5, 10, 20, 40, 64):
    if nc < 64:
        pipe = make_pipeline(
            StandardScaler(), PCA(n_components=nc, svd_solver="full"), LogisticRegression(max_iter=1000)
        )
    else:
        pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    t0 = time.perf_counter()
    pipe.fit(X_train, y_train)
    elapsed = float(time.perf_counter() - t0)
    acc = float(pipe.score(X_test, y_test))
    rows.append(dict(n_components=nc, fit_time=elapsed, accuracy=acc))

results = pd.DataFrame(rows, columns=["n_components", "fit_time", "accuracy"])
acc_full = float(results.loc[results["n_components"] == 64, "accuracy"].iloc[0])
knee_n = int(results.loc[results["accuracy"] >= 0.95 * acc_full, "n_components"].iloc[0])
