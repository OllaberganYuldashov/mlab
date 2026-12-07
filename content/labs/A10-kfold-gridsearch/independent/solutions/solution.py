import time

import mlab
from sklearn.model_selection import GridSearchCV, KFold, RandomizedSearchCV
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

df = mlab.load("{dataset}")
X = df.drop(columns=["{target}"])
y = df["{target}"]
cv = KFold(n_splits={folds}, shuffle=True, random_state={seed})

param_space = dict(
    kneighborsclassifier__n_neighbors=[1, 3, 5, 7, 9, 11],
    kneighborsclassifier__weights=["uniform", "distance"],
    kneighborsclassifier__p=[1, 2],
)

t0 = time.perf_counter()
grid = GridSearchCV(
    make_pipeline(StandardScaler(), KNeighborsClassifier()),
    param_grid=param_space,
    cv=cv,
).fit(X, y)
grid_time = float(time.perf_counter() - t0)
grid_best_score = float(grid.best_score_)
grid_best_params = dict(grid.best_params_)
grid_n_candidates = len(grid.cv_results_["params"])

t1 = time.perf_counter()
rand = RandomizedSearchCV(
    make_pipeline(StandardScaler(), KNeighborsClassifier()),
    param_distributions=param_space,
    n_iter=10,
    cv=cv,
    random_state={seed},
).fit(X, y)
rand_time = float(time.perf_counter() - t1)
rand_best_score = float(rand.best_score_)
rand_best_params = dict(rand.best_params_)
rand_n_candidates = len(rand.cv_results_["params"])

score_diff = float(grid_best_score - rand_best_score)
speedup = float(grid_time / rand_time) if rand_time > 0 else 1.0
conclusion = (
    f"RandomizedSearchCV {rand_n_candidates} ta kombinatsiya bilan GridSearchCV ({grid_n_candidates}) "
    f"dan {speedup:.2f}x tezroq ishladi, natija farqi: {score_diff:.4f}."
)
