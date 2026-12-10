import pandas as pd
from datetime import datetime
import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv
import os



def extract_data(file_path):
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error extracting data: {e}")
        return None
file_path = r"C:\Users\user\Downloads\fintrust_bank_transactions.csv"
raw_data = extract_data(file_path)
#print(raw_data.head(10))

#transformation

def transform_data(df, output_file_path):
    try:
        #handle missing values by dropping rows with any NaN values
        df.fillna({ 'merchant_name': 'Unknown','risk_score': 0}, inplace=True)
        #transformam dates to datetime format
        df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors='coerce')
        #transaction time to time formate
        df['transaction_time'] = pd.to_datetime(df['transaction_time'], format='%H:%M:%S', errors='coerce').dt.time 
        #create new column for year_month
        df['transaction_year_month'] = df['transaction_date'].dt.to_period('M')
        #standardize transaction_status
        df['status'] = df['status'].str.capitalize()

        #save the transformed data to a new CSV file
        df.to_csv(output_file_path, index=False)    
        print(f"Transformed data saved to {output_file_path}")
    except Exception as e:
        print(f"Error transforming data: {e}")

output_file_path = r"C:\Users\user\Downloads\transformed_transactions.csv"
transform_data(raw_data, output_file_path) 


def load_data(output_file_path, db_config, table_name):
    conn = None

    try:
        # Read the transformed CSV file
        df = pd.read_csv(output_file_path)

        if df.empty:
            print("The transformed CSV file is empty. Nothing to load.")
            return

        print(f"File loaded: {output_file_path}")
        print(f"Records found in CSV: {len(df)}")

        # Connect to PostgreSQL
        conn = psycopg2.connect(**db_config)

        with conn.cursor() as cursor:

            # Confirm the database and schema
            cursor.execute("""
                SELECT current_database(), current_schema();
            """)

            database_name, schema_name = cursor.fetchone()

            print(f"Connected database: {database_name}")
            print(f"Database schema: {schema_name}")

            # Create table if it does not exist
            columns = list(df.columns)

            create_table_query = sql.SQL(
                "CREATE TABLE IF NOT EXISTS {} ({})"
            ).format(
                sql.Identifier(table_name),
                sql.SQL(', ').join(
                    sql.SQL("{} TEXT").format(sql.Identifier(col))
                    for col in columns
                )
            )

            cursor.execute(create_table_query)

            # Prepare insert query
            insert_query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({})"
            ).format(
                sql.Identifier(table_name),
                sql.SQL(', ').join(
                    map(sql.Identifier, columns)
                ),
                sql.SQL(', ').join(
                    sql.Placeholder() for _ in columns
                )
            )

            # Insert records
            records = [
                tuple(
                    None if pd.isna(value) else str(value)
                    for value in row
                )
                for row in df.itertuples(index=False, name=None)
            ]

            cursor.executemany(insert_query, records)

        # Commit transaction
        conn.commit()

        # Verify records in PostgreSQL
        with conn.cursor() as cursor:
            cursor.execute(
                sql.SQL("SELECT COUNT(*) FROM {}").format(
                    sql.Identifier(table_name)
                )
            )

            total_records = cursor.fetchone()[0]

        print("--------------------------------")
        print("ETL LOAD COMPLETED")
        print(f"Records processed: {len(records)}")
        print(f"Records currently in table: {total_records}")
        print(f"Database: {database_name}")
        print(f"Table: {schema_name}.{table_name}")
        print("--------------------------------")

    except Exception as e:
        if conn:
            conn.rollback()

        print(f"Error loading data: {e}")

    finally:
        if conn:
            conn.close()
            print("Database connection closed.")
#call lod_data function with the output file path and database configuration

if __name__ == "__main__":
    load_dotenv()  # Load environment variables from .env file  
    db_config = {
        "host": os.getenv("DB_HOST"),
        "database": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USERNAME"),
        "password": os.getenv("DB_PASSWORD"),
        "port": os.getenv("DB_PORT")}
    load_data(output_file_path, db_config, "transactions")
