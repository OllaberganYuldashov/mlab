import matplotlib.pyplot as plt
import mlab
from sklearn.linear_model import Lasso, Ridge
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

df = mlab.load("{dataset}")
X = df.drop(columns=["{target}"]).select_dtypes("number")
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state={seed})

scaler = StandardScaler().fit(X_train)
X_train_s = scaler.transform(X_train)
X_test_s = scaler.transform(X_test)

alphas = [0.01, 0.1, 1.0, 10.0, 100.0]
ridge_scores = {}
lasso_scores = {}
lasso_zeros = {}
for a in alphas:
    ridge = Ridge(alpha=a).fit(X_train_s, y_train)
    lasso = Lasso(alpha=a, max_iter=5000).fit(X_train_s, y_train)
    ridge_scores[a] = float(ridge.score(X_test_s, y_test))
    lasso_scores[a] = float(lasso.score(X_test_s, y_test))
    lasso_zeros[a] = int((lasso.coef_ == 0).sum())

best_ridge_alpha = max(ridge_scores, key=lambda k: ridge_scores[k])
best_lasso_alpha = max(lasso_scores, key=lambda k: lasso_scores[k])

fig, ax = plt.subplots()
ax.plot(alphas, [ridge_scores[a] for a in alphas], marker="o", label="Ridge")
ax.plot(alphas, [lasso_scores[a] for a in alphas], marker="s", label="Lasso")
ax.set_xscale("log")
ax.set_xlabel("alpha (log)")
ax.set_ylabel("Test R²")
ax.legend()

conclusion = (
    f"Eng yaxshi alpha: Ridge={best_ridge_alpha}, Lasso={best_lasso_alpha}; "
    f"katta alpha da Lasso koeffitsientlarni nolga tushiradi."
)
