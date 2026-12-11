import pandas as pd
from datetime import datetime
import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv
import os
import logging
from dags.messages import send_failure_alert 

#cinfigure logging
from dags.logging_config import setup_logging

logger = setup_logging()
logger.info("Starting bank ETL pipeline")
logger.warning("Some records have missing merchant names")
logger.error("Database connection failed")
logger.critical("ETL pipeline terminated unexpectedly")

def extract_data(file_path):
    try:
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None
        else:
            df = pd.read_csv(file_path)
            return df
    except Exception as e:
        logger.error(f"Error extracting data: {e}")
        return None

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
        #remove duplicates based on transaction_id
        df.drop_duplicates(subset='transaction_id', keep='first', inplace=True)
        #ensure numeric columns are numeric
        numeric_columns = ['amount', 'risk_score', 'balance_before', 'balance_after']
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')   
        #save the transformed data to a new CSV file
        df.to_csv(output_file_path, index=False)    
        logger.info(f"Transformed data saved to {output_file_path}")
    except Exception as e:
        logger.error(f"Error transforming data: {e}")

def load_data(output_file_path, db_config, table_name):
    conn = None

    try:
        # Read the transformed CSV file
        df = pd.read_csv(output_file_path)

        if df.empty:
            logger.info("The transformed CSV file is empty. Nothing to load.")
            return

        logger.info(f"File loaded: {output_file_path}")
        logger.info(f"Records found in CSV: {len(df)}")

        # Connect to PostgreSQL
        conn = psycopg2.connect(**db_config)

        with conn.cursor() as cursor:

            # Confirm the database and schema
            cursor.execute("""
                SELECT current_database(), current_schema();
            """)

            database_name, schema_name = cursor.fetchone()

            logger.info(f"Connected database: {database_name}")
            logger.info(f"Database schema: {schema_name}")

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
                "INSERT INTO {} ({}) VALUES ({})" \
                #"ON CONFLICT (transaction_id) DO NOTHING"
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

        logger.info("--------------------------------")
        logger.info("ETL LOAD COMPLETED")
        logger.info(f"Records processed: {len(records)}")
        logger.info(f"Records currently in table: {total_records}")
        logger.info(f"Database: {database_name}")
        logger.info(f"Table: {schema_name}.{table_name}")
        logger.info("--------------------------------")

    except Exception as e:
        if conn:
            conn.rollback()

        logger.error(f"Error loading data: {e}")
        raise Exception(f"Error loading data: {e}")

    finally:
        if conn:
            conn.close()
            logger.info("Database connection closed.")
#call lod_data function with the output file path and database configuration

def run_etl():

    load_dotenv()

    db_config = {
        "host": os.getenv("DB_HOST"),
        "database": os.getenv("POSTGRES_DB"),
        "user": os.getenv("POSTGRES_USER"),
        "password": os.getenv("POSTGRES_PASSWORD"),
        "port": os.getenv("DB_PORT")
    }

    try:
        logger.info("Starting Bank ETL Pipeline")

        file_path = "/opt/airflow/dags/data/fintrust_bank_transactions.csv"

        output_file_path = "/opt/airflow/dags/data/transformed_transactions.csv"

        # Extraction
        raw_data = extract_data(file_path)

        if raw_data is None or raw_data.empty:
            raise ValueError("No data extracted")

        # Transformation
        transform_data(raw_data, output_file_path)

        # Loading
        load_data(output_file_path, db_config, "transactions")

        logger.info("ETL pipeline completed successfully")

    except Exception as e:

        logger.exception("ETL Pipeline Failed")

        """send_failure_alert(
            stage="Bank Transactions ETL",
            error_message=str(e),
            error_time=datetime.now()
        )"""

        raise

if __name__ == "__main__":
    run_etl()
