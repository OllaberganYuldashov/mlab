import matplotlib.pyplot as plt
import mlab
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

df = mlab.load("{dataset}")
classes = sorted(df["{target}"].unique())[:2]
sub = df[df["{target}"].isin(classes)].copy()
y = (sub["{target}"] == classes[1]).astype(int)
feat_cols = list(sub.drop(columns=["{target}"]).select_dtypes("number").columns[:2])
X = sub[feat_cols]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state={seed}, stratify=y
)
scaler = StandardScaler().fit(X_train)
X_train_s = scaler.transform(X_train)
X_test_s = scaler.transform(X_test)

model = LogisticRegression(C={c}, max_iter=1000).fit(X_train_s, y_train)
proba = model.predict_proba(X_test_s)[:, 1]

thresholds = [0.3, 0.5, 0.7]
pos_counts = {}
acc_by_threshold = {}
for thr in thresholds:
    preds = (proba >= thr).astype(int)
    pos_counts[thr] = int(preds.sum())
    acc_by_threshold[thr] = float(accuracy_score(y_test, preds))

best_threshold = max(thresholds, key=lambda thr: acc_by_threshold[thr])

x_min, x_max = X_train_s[:, 0].min() - 1.0, X_train_s[:, 0].max() + 1.0
y_min, y_max = X_train_s[:, 1].min() - 1.0, X_train_s[:, 1].max() + 1.0
xx, yy = np.meshgrid(np.linspace(x_min, x_max, 80), np.linspace(y_min, y_max, 80))
zz = model.predict_proba(np.c_[xx.ravel(), yy.ravel()])[:, 1].reshape(xx.shape)

fig, ax = plt.subplots()
ax.contourf(xx, yy, zz, levels=[0.0, 0.3, 0.5, 0.7, 1.0], alpha=0.35)
ax.scatter(X_test_s[:, 0], X_test_s[:, 1], c=y_test, edgecolors="k")
ax.set_xlabel(feat_cols[0])
ax.set_ylabel(feat_cols[1])
ax.set_title("Logistik regressiya qaror chegarasi")

conclusion = (
    f"Chegara oshganda musbat bashoratlar soni kamayadi "
    f"(0.3 -> {pos_counts[0.3]}, 0.5 -> {pos_counts[0.5]}, 0.7 -> {pos_counts[0.7]}); "
    f"eng yaxshi chegara: {best_threshold}."
)
