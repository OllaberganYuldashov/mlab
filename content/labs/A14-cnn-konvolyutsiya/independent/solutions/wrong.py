import mlab
import numpy as np
from scipy.signal import correlate2d
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# Xato: Sobel yadrolari o'rniga bitta variant yadrosi 3 marta takrorlangan
df = mlab.load("digits")
images = df.drop(columns=["digit"]).to_numpy().reshape(-1, 8, 8)
y = df["digit"]

K_var = np.array({kernel})
kernels = [K_var, K_var, K_var]


def conv_relu(img, k):
    return np.maximum(correlate2d(img, k, mode="valid"), 0)


def pool2x2(fm):
    return fm.reshape(3, 2, 3, 2).max(axis=(1, 3))


fmaps = np.stack([conv_relu(images[{image}], k) for k in kernels])
pooled_maps = np.stack([pool2x2(fm) for fm in fmaps])

F_multi = np.array(
    [np.concatenate([pool2x2(conv_relu(img, k)).ravel() for k in kernels]) for img in images]
)
F_single = F_multi[:, :9].copy()

Fm_train, Fm_test, y_train, y_test = train_test_split(
    F_multi, y, test_size={test_size}, random_state={seed}, stratify=y
)
Fs_train, Fs_test, _, _ = train_test_split(
    F_single, y, test_size={test_size}, random_state={seed}, stratify=y
)

acc_multi = float(
    make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    .fit(Fm_train, y_train)
    .score(Fm_test, y_test)
)
acc_single = float(
    make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    .fit(Fs_train, y_train)
    .score(Fs_test, y_test)
)

conclusion = "Uchta bir xil yadro ishlatildi va natijalar bitta yadro bilan deyarli teng chiqdi."
