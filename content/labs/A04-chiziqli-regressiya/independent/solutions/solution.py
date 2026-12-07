import matplotlib.pyplot as plt
import mlab
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

df = mlab.load("{dataset}")
X = df[{features}]
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size={test_size}, random_state={seed})

train_r2 = {}
test_r2 = {}
for d in range(1, 6):
    pipe = make_pipeline(StandardScaler(), PolynomialFeatures(degree=d), LinearRegression()).fit(X_train, y_train)
    train_r2[d] = float(pipe.score(X_train, y_train))
    test_r2[d] = float(pipe.score(X_test, y_test))

best_degree = max(test_r2, key=lambda k: test_r2[k])
best_test_r2 = float(test_r2[best_degree])

degrees = list(range(1, 6))
fig, ax = plt.subplots()
ax.plot(degrees, [train_r2[d] for d in degrees], marker="o", label="train")
ax.plot(degrees, [test_r2[d] for d in degrees], marker="s", label="test")
ax.set_xlabel("Polinom darajasi")
ax.set_ylabel("R²")
ax.legend()
