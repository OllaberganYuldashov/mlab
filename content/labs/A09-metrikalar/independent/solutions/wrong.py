# Namunaviy noto'g'ri yechim: undersampling qilinmagan, qattiq noto'g'ri qiymatlar, bo'sh grafik.
import matplotlib.pyplot as plt
import mlab

df = mlab.load("{dataset}")
imb_pos_rate = 0.5
dummy_acc = 0.5
dummy_auc = 0.9
plain_acc = 0.5
plain_f1 = 0.0
plain_auc = 0.5
bal_acc = 0.5
bal_f1 = 0.0
bal_auc = 0.5
fig, ax = plt.subplots()
conclusion = "qisqa"
