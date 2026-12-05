import os
import requests
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))

API_URL = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/covid-19-passages-aux-urgences-et-actes-sos-medecins-departement/records"

def run_phase1_pipeline():
    cleaned_data = []
    limit = 100
    
# Pull 5 pages (500 rows = ~125 consecutive weeks for each of our 4 departments)
    for page in range(5):
        offset = limit * page

        params = {
            "limit": limit,
            "offset": offset,
            # 1: Add the 4 hospital departments ("44", "69", "75", "92") inside IN (...)
            "where": 'sursaud_cl_age_gene="Tous âges" AND dep IN ("44", "69", "75", "92")',
            # 2: Sort the API results by date_complet from newest to oldest ("date_complet DESC")
            "order_by": "date_complet DESC"
        }

 
        print(f"Fetching page {page + 1} (offset={offset})...")
        response = requests.get(API_URL, params=params, timeout=10)
        response.raise_for_status() # Automatically stops if status_code != 200
        
        for row in response.json()["results"]:
            cleaned_data.append({
                "visit_date": row["date_complet"],
                "department_code": row["dep"],
                "er_rate": row["taux_passages_covid_sau"]
            })

    # 2. Schema Types & Deduplication
    df = pd.DataFrame(cleaned_data)
    
    # Convert string dates into real SQL Date objects and fill empty rates with 0.0
    df["visit_date"] = pd.to_datetime(df["visit_date"]).dt.date
    df["er_rate"] = df["er_rate"].fillna(0.0).astype(float)


    # Step A: Sort so the highest er_rate is ALWAYS first
    df = df.sort_values(by=["visit_date", "department_code", "er_rate"], ascending=[True, True, False])

    # Step B: Now drop duplicates safely
    df = df.drop_duplicates(subset=["visit_date", "department_code"])
    
# 3. Production Idempotent Load
    with engine.begin() as conn:
        # Step A: Create the table ONCE if it doesn't exist, defining a strict Primary Key
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS raw_er_visits (
                visit_date DATE,
                department_code VARCHAR(10),
                er_rate FLOAT,
                PRIMARY KEY (visit_date, department_code)
            );
        """))
        
        # Step B: Empty old rows safely WITHOUT dropping the table structure,
        # OR delete matching dates before appending
        conn.execute(text("TRUNCATE TABLE raw_er_visits;"))

    # Pandas inserts rows into our existing PostgreSQL table without destroying its structure!
    df.to_sql(name="raw_er_visits", con=engine, if_exists="append", index=False)
    print(f"Loaded {len(df)} unique rows into Neon PostgreSQL using APPEND mode.")

    with engine.connect() as conn:
        sql_check = text("""
            SELECT department_code, visit_date, er_rate,
                   SUM(er_rate) OVER (PARTITION BY department_code ORDER BY visit_date) AS running_rate
            FROM raw_er_visits
            LIMIT 5;
        """)
        rows = conn.execute(sql_check).fetchall()
        print("\n--- Live PostgreSQL Window Function Result ---")
        for r in rows:
            print(r)

if __name__ == "__main__":
    run_phase1_pipeline()