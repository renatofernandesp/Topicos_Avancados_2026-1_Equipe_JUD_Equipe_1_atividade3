import pandas as pd

df_bench = pd.read_parquet("Dataset/oab-bench.parquet")
print("=== Renato's Abertas Subset (indexes 20 to 29 / questions 21 to 30) ===")
print("Shape of bench:", df_bench.shape)
renato_bench = df_bench.iloc[20:30]
print(renato_bench[['question_id', 'category']])

df_exams = pd.read_parquet("Dataset/oab_exams.parquet")
print("\n=== Renato's Múltipla Escolha Subset (indexes 212 to 317 / questions 213 to 318) ===")
print("Shape of exams:", df_exams.shape)
renato_exams = df_exams.iloc[212:318]
print(renato_exams[['id', 'question_number', 'exam_id', 'question_type']].head(5))
print(renato_exams[['id', 'question_number', 'exam_id', 'question_type']].tail(5))
