import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# 1. Load the hidden DATABASE_URL from your .env file into Windows memory
load_dotenv()
db_url = os.getenv("DATABASE_URL")

# 2. Create the SQLAlchemy database engine (the bridge to Neon in the cloud)
engine = create_engine(db_url)

# 3. Open a connection and run a test SQL query
with engine.connect() as connection:
    query = text("SELECT 'Connected!';")
    
    result = connection.execute(query)
    print(result.fetchone())