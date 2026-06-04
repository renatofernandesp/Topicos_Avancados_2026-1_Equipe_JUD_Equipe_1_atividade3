import pandas as pd

df = pd.read_parquet("Dataset/oab-bench.parquet")
print("Bench columns:", df.columns)
print("Sample row:")
print(df.iloc[0])
