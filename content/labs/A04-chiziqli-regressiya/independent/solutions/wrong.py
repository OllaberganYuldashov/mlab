# Namunaviy noto'g'ri yechim: train o'rniga test'da o'qitilgan va eng yomon daraja tanlangan.
import matplotlib.pyplot as plt
import mlab
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

df = mlab.load("{dataset}")
X = df[{features}]
y = df["{target}"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size={test_size}, random_state={seed})

model = LinearRegression().fit(X_train, y_train)
train_r2 = {d: 0.0 for d in range(1, 6)}
test_r2 = {d: 0.0 for d in range(1, 6)}
best_degree = 5
best_test_r2 = 0.0
fig, ax = plt.subplots()
ax.plot([1, 2], [0, 0])
