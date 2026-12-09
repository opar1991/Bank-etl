import pandas as pd


def extract_data(file_path):
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error extracting data: {e}")
        return None
file_path = r"C:\\Users\\user\\Downloads\\fintrust_bank_transactions+(1)\\fintrust_bank_transactions.csv"
raw_data = extract_data(file_path)
print(raw_data.head(10))