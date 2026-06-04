import pandas as pd

df = pd.read_parquet("Dataset/oab-bench.parquet")
print("Row 0:")
print("question_id:", df.iloc[0]['question_id'])
print("category:", df.iloc[0]['category'])
print("turns:", df.iloc[0]['turns'])
print("values:", df.iloc[0]['values'])
print("system:", df.iloc[0]['system'])

print("\nRow 1:")
print("question_id:", df.iloc[1]['question_id'])
print("category:", df.iloc[1]['category'])
print("turns:", df.iloc[1]['turns'])
print("values:", df.iloc[1]['values'])
print("system:", df.iloc[1]['system'])
