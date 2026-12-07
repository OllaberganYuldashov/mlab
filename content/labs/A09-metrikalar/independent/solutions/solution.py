import matplotlib.pyplot as plt
import mlab
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

df = mlab.load("{dataset}")
neg_df = df[df["{target}"] != "{positive}"]
pos_df = df[df["{target}"] == "{positive}"]
n_pos = max(10, round(len(neg_df) / 9))
pos_sub = pos_df.sample(n=n_pos, random_state={seed})
imb_df = pd.concat([neg_df, pos_sub], ignore_index=True)

X = imb_df.drop(columns=["{target}"])
y = (imb_df["{target}"] == "{positive}").astype(int)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state={seed}, stratify=y
)
scaler = StandardScaler().fit(X_train)
X_train_s = scaler.transform(X_train)
X_test_s = scaler.transform(X_test)

imb_pos_rate = float(y.mean())
dummy = DummyClassifier(strategy="most_frequent").fit(X_train_s, y_train)
dummy_acc = float(dummy.score(X_test_s, y_test))
dummy_auc = float(roc_auc_score(y_test, dummy.predict_proba(X_test_s)[:, 1]))

lr_plain = LogisticRegression(max_iter=1000).fit(X_train_s, y_train)
plain_proba = lr_plain.predict_proba(X_test_s)[:, 1]
plain_acc = float(lr_plain.score(X_test_s, y_test))
plain_f1 = float(f1_score(y_test, lr_plain.predict(X_test_s), zero_division=0))
plain_auc = float(roc_auc_score(y_test, plain_proba))

lr_bal = LogisticRegression(class_weight="balanced", max_iter=1000).fit(X_train_s, y_train)
bal_proba = lr_bal.predict_proba(X_test_s)[:, 1]
bal_acc = float(lr_bal.score(X_test_s, y_test))
bal_f1 = float(f1_score(y_test, lr_bal.predict(X_test_s), zero_division=0))
bal_auc = float(roc_auc_score(y_test, bal_proba))

fpr_p, tpr_p, _ = roc_curve(y_test, plain_proba)
fpr_b, tpr_b, _ = roc_curve(y_test, bal_proba)
fig, ax = plt.subplots()
ax.plot(fpr_p, tpr_p, label=f"Plain (AUC={plain_auc:.2f})")
ax.plot(fpr_b, tpr_b, label=f"Balanced (AUC={bal_auc:.2f})")
ax.plot([0, 1], [0, 1], linestyle="--", label="Tasodifiy (0.50)")
ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")
ax.legend()

conclusion = (
    f"Nobalans datasetda Dummy model {dummy_acc:.2%} accuracy oladi, lekin ROC-AUC={dummy_auc:.2f}; "
    f"shuning uchun accuracy aldaydi, ROC-AUC va F1 real sifatni ko'rsatadi."
)
