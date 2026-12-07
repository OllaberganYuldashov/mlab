import matplotlib.pyplot as plt
import mlab
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

df = mlab.load("{dataset}")
X = StandardScaler().fit_transform(df.drop(columns=["{target}"]))

inertias = {}
silhouettes = {}
for kk in range(1, 9):
    km = KMeans(n_clusters=kk, n_init=10, random_state={seed}).fit(X)
    inertias[kk] = float(km.inertia_)
    if kk >= 2:
        silhouettes[kk] = float(silhouette_score(X, km.labels_))

best_k_sil = max(silhouettes.items(), key=lambda item: (item[1], -item[0]))[0]

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].plot(list(inertias.keys()), list(inertias.values()), marker="o")
axes[0].set_xlabel("k")
axes[0].set_ylabel("Inertia")
axes[0].set_title("Elbow usuli")

axes[1].plot(list(silhouettes.keys()), list(silhouettes.values()), marker="o")
axes[1].set_xlabel("k")
axes[1].set_ylabel("Silhouette")
axes[1].set_title("Silhouette usuli")
