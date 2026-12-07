import matplotlib.pyplot as plt
import mlab
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

df = mlab.load("{dataset}")
X = df.drop(columns=["{target}"])
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state={seed}, stratify=y
)
scaler = StandardScaler().fit(X_train)
X_train_s = scaler.transform(X_train)
X_test_s = scaler.transform(X_test)

k_values = [1, 3, 5, 7, 9, 11, 15]
knn_train = {}
knn_test = {}
for kv in k_values:
    clf = KNeighborsClassifier(n_neighbors=kv).fit(X_train_s, y_train)
    knn_train[kv] = float(clf.score(X_train_s, y_train))
    knn_test[kv] = float(clf.score(X_test_s, y_test))

depths = [1, 2, 3, 4, 5, 6, 8]
tree_train = {}
tree_test = {}
for depth in depths:
    clf = DecisionTreeClassifier(max_depth=depth, random_state={seed}).fit(X_train, y_train)
    tree_train[depth] = float(clf.score(X_train, y_train))
    tree_test[depth] = float(clf.score(X_test, y_test))

best_k = max(k_values, key=lambda kv: knn_test[kv])
best_depth = max(depths, key=lambda depth: tree_test[depth])
knn_gap = float(knn_train[{k}] - knn_test[{k}])
tree_gap = float(tree_train[{max_depth}] - tree_test[{max_depth}])

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].plot(k_values, [knn_train[kv] for kv in k_values], marker="o", label="Train")
axes[0].plot(k_values, [knn_test[kv] for kv in k_values], marker="s", label="Test")
axes[0].set_xlabel("k")
axes[0].set_ylabel("Accuracy")
axes[0].set_title("k-NN")
axes[0].legend()

axes[1].plot(depths, [tree_train[d] for d in depths], marker="o", label="Train")
axes[1].plot(depths, [tree_test[d] for d in depths], marker="s", label="Test")
axes[1].set_xlabel("max_depth")
axes[1].set_ylabel("Accuracy")
axes[1].set_title("Decision Tree")
axes[1].legend()

conclusion = (
    f"k-NN da k=1 da overfitting kuchli (eng yaxshi k={best_k}); "
    f"qarorlar daraxtida chuqurlik oshganda train 1.0 ga yaqinlashadi (eng yaxshi depth={best_depth})."
)
