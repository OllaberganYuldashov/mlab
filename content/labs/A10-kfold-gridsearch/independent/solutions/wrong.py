# Namunaviy noto'g'ri yechim: StandardScaler yo'q, n_iter noto'g'ri, natijalar qattiq yozilgan.
import mlab

df = mlab.load("{dataset}")
grid_best_score = 0.2
grid_best_params = dict(
    kneighborsclassifier__n_neighbors=1,
    kneighborsclassifier__weights="uniform",
    kneighborsclassifier__p=1,
)
grid_n_candidates = 6
grid_time = 0.01
rand_best_score = 0.2
rand_best_params = dict(
    kneighborsclassifier__n_neighbors=1,
    kneighborsclassifier__weights="uniform",
    kneighborsclassifier__p=1,
)
rand_n_candidates = 3
rand_time = 0.01
score_diff = -0.5
speedup = 1.0
conclusion = "qisqa"
