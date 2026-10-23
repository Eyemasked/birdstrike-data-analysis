from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "strikes.parquet"

df = pd.read_parquet(DATA_PATH)

# if __name__ == "__main__":
#    print(df.shape)
#    print(df.head(50))

print(df.info(verbose=True, show_counts=True))
print(df.info())
