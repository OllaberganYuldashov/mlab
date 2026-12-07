import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import make_moons
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# Xato: MLPClassifier o'rniga chiziqli LogisticRegression ishlatilgan
X, y = make_moons(n_samples=300, noise=0.25, random_state={seed})
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size={test_size}, random_state={seed}, stratify=y
)

x_min, x_max = X[:, 0].min() - 0.5, X[:, 0].max() + 0.5
y_min, y_max = X[:, 1].min() - 0.5, X[:, 1].max() + 0.5
xx, yy = np.meshgrid(np.linspace(x_min, x_max, 50), np.linspace(y_min, y_max, 50))
grid = np.c_[xx.ravel(), yy.ravel()]

train_scores = {}
test_scores = {}
fig, axes = plt.subplots(2, 2, figsize=(10, 8))

for ax, h in zip(axes.flat, (1, 3, 10, 50), strict=True):
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)
    train_scores[h] = float(model.score(X_train, y_train))
    test_scores[h] = float(model.score(X_test, y_test))
    zz = model.predict(grid).reshape(xx.shape)
    ax.contourf(xx, yy, zz, alpha=0.3)
    ax.scatter(X_test[:, 0], X_test[:, 1], c=y_test, s=20)
    ax.set_title(f"hidden={h}")

best_hidden = 1
