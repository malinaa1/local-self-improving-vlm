import pandas as pd, json
for f in ['data/benchmarks/mmmu/accounting_validation.parquet','data/benchmarks/mathvista/testmini.parquet','data/benchmarks/chartqa/test.parquet','data/benchmarks/code/humaneval.parquet','data/benchmarks/code/mbpp_test.parquet']:
    df=pd.read_parquet(f).head(1)
    print('\n##',f)
    for c in df.columns:
        v=df.iloc[0][c]
        if isinstance(v,dict) and 'bytes' in v:
            print(c, 'image-bytes', len(v['bytes']))
        else:
            s=str(v)
            print(c, type(v).__name__, s[:300].replace('\n',' '))
