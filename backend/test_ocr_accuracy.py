import os
from app import create_app
from ocr_engine import parse_medicine_text, match_medicines_with_db, normalize_text

test_cases = [
    {
        "description": "Clear matching with strength",
        "input": "Paracetamol 500mg 1-0-1",
    },
    {
        "description": "Conflicting strength penalty",
        "input": "Amoxicillin 250mg", # DB has 500mg
    },
    {
        "description": "Ambiguous match",
        "input": "Cetirizine 10", # Might match Cetirizine 10mg tablet or syrup
    },
    {
        "description": "Noisy OCR data",
        "input": "1. Paracetarnol 500 mg tab bd x 5 days"
    },
    {
        "description": "Unknown Medicine",
        "input": "SomeWeirdDrug 100mg"
    }
]

app = create_app()
with app.app_context():
    print("Running OCR NLP Tests...\n")
    for tc in test_cases:
        print(f"--- Test Case: {tc['description']} ---")
        print(f"Input: {tc['input']}")
        
        candidates = parse_medicine_text(tc['input'])
        print(f"Parsed Candidates: {candidates}")
        
        if candidates:
            results, avg_conf = match_medicines_with_db(candidates)
            for res in results:
                print(f"Match Status: {res['match_status']}")
                print(f"Confidence: {res['confidence_score']}")
                if res['candidate_medicines']:
                    print("Ambiguous Options:")
                    for cand in res['candidate_medicines']:
                        print(f" - {cand['med_name']} ({cand['score']})")
        else:
            print("No candidates parsed.")
        print("\n")
