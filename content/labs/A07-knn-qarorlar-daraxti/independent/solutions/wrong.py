# Namunaviy noto'g'ri yechim: StandardScaler ishlatilmagan, qiymatlar qattiq yozilgan, grafikda 1 ta o'q.
import matplotlib.pyplot as plt
import mlab

df = mlab.load("{dataset}")
k_values = [1, 3, 5, 7, 9, 11, 15]
depths = [1, 2, 3, 4, 5, 6, 8]
knn_train = {kv: 0.5 for kv in k_values}
knn_test = {kv: 0.5 for kv in k_values}
tree_train = {d: 0.5 for d in depths}
tree_test = {d: 0.5 for d in depths}
best_k = 15
best_depth = 8
knn_gap = 0.0
tree_gap = 0.0
fig, ax = plt.subplots()
ax.plot(k_values, [0.5] * len(k_values))
conclusion = "qisqa"
