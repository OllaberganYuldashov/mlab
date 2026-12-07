import time

import matplotlib.pyplot as plt
import mlab
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC

df = mlab.load("{dataset}")
X = df.drop(columns=["{target}"])
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state={seed}, stratify=y
)
scaler = StandardScaler().fit(X_train)
X_train_s = scaler.transform(X_train)
X_test_s = scaler.transform(X_test)

kernels = ["linear", "rbf", "poly"]
acc_by_kernel = {}
support_by_kernel = {}
time_by_kernel = {}
for krn in kernels:
    t0 = time.perf_counter()
    clf = SVC(kernel=krn, C={c}, degree=3, gamma="scale").fit(X_train_s, y_train)
    time_by_kernel[krn] = float(time.perf_counter() - t0)
    acc_by_kernel[krn] = float(clf.score(X_test_s, y_test))
    support_by_kernel[krn] = int(clf.n_support_.sum())

best_kernel = max(kernels, key=lambda krn: acc_by_kernel[krn])
fewest_support_kernel = min(kernels, key=lambda krn: support_by_kernel[krn])

le = LabelEncoder().fit(y_train)
y_train_enc = le.transform(y_train)
y_test_enc = le.transform(y_test)
X_tr2 = X_train_s[:, :2]
X_te2 = X_test_s[:, :2]
x_min, x_max = X_tr2[:, 0].min() - 1.0, X_tr2[:, 0].max() + 1.0
y_min, y_max = X_tr2[:, 1].min() - 1.0, X_tr2[:, 1].max() + 1.0
xx, yy = np.meshgrid(np.linspace(x_min, x_max, 60), np.linspace(y_min, y_max, 60))
grid_pts = np.c_[xx.ravel(), yy.ravel()]

fig, axes = plt.subplots(1, 3, figsize=(12, 4))
for ax, krn in zip(axes, kernels):
    clf2 = SVC(kernel=krn, C={c}, degree=3, gamma="scale").fit(X_tr2, y_train_enc)
    zz = clf2.predict(grid_pts).reshape(xx.shape)
    ax.contourf(xx, yy, zz, alpha=0.35)
    ax.scatter(X_te2[:, 0], X_te2[:, 1], c=y_test_enc, edgecolors="k")
    ax.set_title(f"SVM ({krn})")

conclusion = (
    f"Eng yuqori aniqlik: {best_kernel} ({acc_by_kernel[best_kernel]:.3f}); "
    f"eng kam support vector: {fewest_support_kernel} ({support_by_kernel[fewest_support_kernel]})."
)
