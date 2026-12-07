import matplotlib.pyplot as plt
import mlab

df = mlab.load("{dataset}")
group_stats = df.groupby("{category}")["{column}"].agg(["mean", "median", "std"])
top_group = str(group_stats["mean"].idxmax())

corr_matrix = df.select_dtypes("number").corr()
top3_features = (
    corr_matrix["{column}"].drop("{column}").abs().sort_values(ascending=False).index[:3].tolist()
)

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].hist(df["{column}"], bins={bins})
axes[0].set_xlabel("{column}")
axes[0].set_ylabel("soni")

axes[1].scatter(df["{column}"], df[top3_features[0]])
axes[1].set_xlabel("{column}")
axes[1].set_ylabel(top3_features[0])

conclusions = [
    f"Eng yuqori o'rtacha qiymatga ega guruh: {top_group}.",
    f"Eng kuchli bog'langan belgi: {top3_features[0]}.",
    f"Jami namuna soni {len(df)} ta va taqsimot {bins} bo'lakda ko'rindi.",
]
