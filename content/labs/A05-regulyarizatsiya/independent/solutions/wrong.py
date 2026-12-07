# Namunaviy noto'g'ri yechim: StandardScaler ishlatilmagan va log o'q qo'yilmagan.
import matplotlib.pyplot as plt
import mlab
from sklearn.model_selection import train_test_split

df = mlab.load("{dataset}")
X = df.drop(columns=["{target}"]).select_dtypes("number")
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state={seed})

alphas = [0.01, 0.1, 1.0, 10.0, 100.0]
ridge_scores = {a: 0.0 for a in alphas}
lasso_scores = {a: 0.0 for a in alphas}
lasso_zeros = {a: 0 for a in alphas}
best_ridge_alpha = 100.0
best_lasso_alpha = 100.0
fig, ax = plt.subplots()
ax.plot(alphas, [0.0] * len(alphas))
conclusion = "qisqa"
