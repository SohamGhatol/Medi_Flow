import json
import os
import sys
from flask import has_app_context

# Ensure backend directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.chatbot_kb import ChatbotKB, db


def seed_chatbot_kb():
    """
    Idempotent upsert of drug knowledge base from drugs.json into chatbot_kb table.
    Works whether an existing Flask app context is active or not.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, '..', 'drugs.json')

    if not os.path.exists(json_path):
        print(f"Warning: drugs.json not found at {json_path}")
        return False

    with open(json_path, 'r', encoding='utf-8') as f:
        drugs_data = json.load(f)

    def _upsert():
        loaded = 0
        for drug in drugs_data:
            drug_id = drug.get('drug_id')
            if not drug_id:
                continue
            entry = ChatbotKB.query.filter_by(drug_id=drug_id).first()
            if entry:
                entry.name = drug.get('name')
                entry.data = drug
            else:
                entry = ChatbotKB(
                    drug_id=drug_id,
                    name=drug.get('name'),
                    data=drug
                )
                db.session.add(entry)
            loaded += 1
        db.session.commit()
        print(f"Successfully seeded/upserted {loaded} drugs into chatbot_kb")
        return True

    if has_app_context():
        return _upsert()
    else:
        from app import create_app
        app = create_app()
        with app.app_context():
            return _upsert()


def load_drugs_to_db():
    """Legacy alias for backwards compatibility"""
    return seed_chatbot_kb()


if __name__ == '__main__':
    seed_chatbot_kb()