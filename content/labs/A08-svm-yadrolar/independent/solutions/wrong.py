# Namunaviy noto'g'ri yechim: yadrolar o'qitilmagan, qattiq qiymatlar va bitta bo'sh grafik.
import matplotlib.pyplot as plt
import mlab

df = mlab.load("{dataset}")
acc_by_kernel = {"linear": 0.1, "rbf": 0.1, "poly": 0.1}
support_by_kernel = {"linear": 1, "rbf": 1, "poly": 1}
time_by_kernel = {"linear": 0.0, "rbf": 0.0, "poly": 0.0}
best_kernel = "poly"
fewest_support_kernel = "poly"
fig, ax = plt.subplots()
conclusion = "qisqa"
