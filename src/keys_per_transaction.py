from transaction_history import TxHistory
from pandas import DataFrame

class KeysPerTransaction:
    """_summary_"""    
    def __call__(self, history: TxHistory):
        keys: DataFrame = history.keys

        # Check if the column exists
        if "transaction_id" not in keys.columns:
            raise KeyError("Column 'transaction_id' is missing in the DataFrame")

        # Count occurrences of each transaction_id
        key_counts = keys["transaction_id"].value_counts().reset_index()
        key_counts.columns = ["transaction_id", "key_count"]

        return key_counts