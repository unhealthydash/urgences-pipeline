import os
import json
import glob
import random
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Simulated HL7 v2 Admission Message from a Paris AP-HP Hospital
sample_hl7_message = """MSH|^~\\&|URGENCES|APHP_PARIS|DATABASE|NEON|202611111430||ADT^A01|MSG0001|P|2.5
PID|1||pat-hl7-001^^^APHP||DUPONT^MARIE||19850822|F
PV1|1|E|SAU_75^^^APHP||||doc-99^MOREAU^JEAN|||||||||||enc-hl7-999"""

def parse_clinical_data(folder_path):
    patients = []
    encounters = []
    french_depts = ["75", "92", "93", "44", "69"]
    
    # PART A: Parse FHIR R4 Bundles (Patients + Encounters)
    for filepath in glob.glob(os.path.join(folder_path, "*.json")):
        if "hospital" in filepath or "practitioner" in filepath:
            continue
            
        with open(filepath, 'r', encoding='utf-8') as file:
            bundle = json.load(file)
            
        # Assign a consistent French department to each synthetic patient
        assigned_dept = random.choice(french_depts)
        
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            res_type = resource.get("resourceType")
            
            if res_type == "Patient":
                patients.append({
                    "patient_id": resource["id"],
                    "last_name": resource["name"][0]["family"],
                    "gender": resource["gender"],
                    "birth_date": resource["birthDate"],
                    "department_code": assigned_dept,
                    "source_format": "FHIR_R4"
                })
                
            elif res_type == "Encounter":
                # Extract the start timestamp of the hospital visit
                visit_start = resource["period"]["start"][:10] # Grabs YYYY-MM-DD
                encounters.append({
                    "encounter_id": resource["id"],
                    "patient_id": resource["subject"]["reference"].split(":")[-1],
                    "visit_date": visit_start,
                    "department_code": assigned_dept
                })

    # PART B: Parse HL7 v2 Pipe-Delimited Message
    for line in sample_hl7_message.strip().split("\n"):
        segments = line.split("|")
        
        # Look at the PID line: PID|1||pat-hl7-001^^^APHP||DUPONT^MARIE||19850822|F
        if segments[0] == "PID":
            hl7_patient_id = segments[3].split("^")[0] # Grabs 'pat-hl7-001'
            hl7_last_name = segments[5].split("^")[0]            
            hl7_gender = segments[8]
            
            patients.append({
                "patient_id": hl7_patient_id,
                "last_name": hl7_last_name,
                "gender": "female" if hl7_gender == "F" else "male",
                "birth_date": "1985-08-22",
                "department_code": "75",
                "source_format": "HL7_v2"
            })
  
    print(f"Total Patients Extracted (FHIR + HL7): {len(patients)}")
    print(f"Total Hospital Encounters Extracted: {len(encounters)}")
    
    # --- NOWY KOD DO WYSYŁKI W CHMURĘ ---
    print("Uploading to Neon PostgreSQL...")
    load_dotenv()
    engine = create_engine(os.getenv("DATABASE_URL"))
    
    # 1. Konwersja list na tabele Pandas
    df_patients = pd.DataFrame(patients)
    df_encounters = pd.DataFrame(encounters)

    df_patients.to_sql(name="dim_patients", con=engine, if_exists="replace", index=False)
    df_encounters.to_sql(name="fct_er_encounters", con=engine, if_exists="replace", index=False)
    
    print("Success! FHIR and HL7 data is now in the cloud.")

if __name__ == "__main__":
    parse_clinical_data("./output/fhir")