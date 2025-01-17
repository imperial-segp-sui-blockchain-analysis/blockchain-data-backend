import pandas as pd
from pandas import DataFrame
from src.analysis import Analysis
from src.transaction_history import TxHistory


class ObjectClustering(Analysis):
    def analyse(self, history: TxHistory) -> DataFrame:
        return pd.DataFrame([])
