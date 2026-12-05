FROM python:3.10.11-slim
WORKDIR /app

# 1. Install all required Python packages for Data Engineering
RUN pip install pandas sqlalchemy psycopg2-binary python-dotenv

# 2. Copy the Python script into the container
COPY parse_synthea.py /app

# 3. Copy the output folder containing the FHIR JSON files into the container
# Format: COPY <local_folder> <container_folder>
COPY output/ /app/output/

# Tell Docker to execute the script
CMD ["python", "parse_synthea.py"]