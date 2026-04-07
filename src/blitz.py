import pandas as pd
from sqlalchemy import create_engine

# 1. Insert your connection credentials here
DB_USER = "stanford_readonly_user"
DB_PASSWORD = "ReadOnlyStanford!23"
DB_HOST = "blitz-instance-1.cdu6kma429k4.us-west-2.rds.amazonaws.com" # e.g., 'localhost' or an IP like '192.168.1.50' or a URL
DB_PORT = "5432" # 5432 is the default for PostgreSQL
DB_NAME = "nba" # We know this from your screenshot!

# 2. Create the connection string (SQLAlchemy uses this format)
connection_string = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

try:
    # 3. Create the database engine
    engine = create_engine(connection_string)
    
    print("Connecting to the database...")
    
    # 4. Write your SQL query 
    # NOTE: I am leaving LIMIT 100 here for your very first test. 
    # Once you confirm this prints successfully, delete "LIMIT 100" to pull all 472K rows!
    query = 'SELECT * FROM public.awards LIMIT 100;'
    
    # 5. Pull directly into a pandas DataFrame
    df = pd.read_sql(query, engine)
    
    # 6. Check your success
    print("Success! Here are the first 5 rows:")
    print(df.head())
    
    # Print the column names so you know what data you have to work with
    print("\nColumns available:")
    print(df.columns.tolist())

except Exception as e:
    print(f"Uh oh, connection failed. Error: {e}")

import pandas as pd
from sqlalchemy import create_engine, text

# ... (Keep your connection setup from before) ...

def audit_table(table_name, engine):
    print(f"\n--- AUDITING: {table_name} ---")
    try:
        # 1. Get the Schema (Column names and Types)
        schema_query = f"""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position;
        """
        schema_df = pd.read_sql(schema_query, engine)
        print("Columns & Types:")
        print(schema_df)

        # 2. Get 1 Sample Row to see data formats
        sample_query = f"SELECT * FROM public.{table_name} LIMIT 1;"
        sample_df = pd.read_sql(sample_query, engine)
        print("\nSample Data (First Row):")
        print(sample_df)
        
    except Exception as e:
        print(f"Could not audit {table_name}: {e}")

# Try auditing the 'big' one and a 'today' one
audit_table('playbyplay', engine)
audit_table('playbyplay_today', engine)