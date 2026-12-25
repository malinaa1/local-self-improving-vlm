from datasets import load_dataset
ids=['HuggingFaceM4/ChartQA','xai-org/realworldqa','MathVista/MathVista','MMMU/MMMU','lmms-lab/MMBench']
for x in ids:
    print('##', x)
    try:
        d=load_dataset(x, split='test[:2]', trust_remote_code=True)
        print(d)
    except Exception as e:
        print(type(e).__name__, str(e)[:300])
