import json

# Simulated FHIR R4 Patient Bundle from Synthea
fhir_payload = {
    "resourceType": "Patient",
    "id": "pat-9921",
    "name": [
        {
            "use": "official",
            "family": "Martin",
            "given": ["Lucas", "Pierre"]
        }
    ],
    "birthDate": "1992-04-15"
}

def parse_patient(patient_json):
    print("Parsing FHIR Patient Record...")
    
    # Extract the patient's ID
    patient_id = patient_json["id"]
    
    # Extract the patient's family name (last name)
    # Hint: Use the exact list and dictionary indexing you just practiced!
    last_name = patient_json["name"][0]["family"]
    
    # Extract the birth date
    birth_date = patient_json["birthDate"]
    
    # Pack it into a clean flat dictionary (this will later go to PostgreSQL)
    flat_record = {
        "patient_id": patient_id,
        "last_name": last_name,
        "birth_date": birth_date
    }
    
    print(f"Flattened Record: {json.dumps(flat_record, indent=2)}")
    return flat_record

if __name__ == "__main__":
    parse_patient(fhir_payload)