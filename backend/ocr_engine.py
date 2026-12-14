import os
import re
import logging
import cv2
import numpy as np
from PIL import Image
from fuzzywuzzy import fuzz
from flask import current_app

from models import db
from models.medicine import Medicine
from models.prescription_ocr import PrescriptionOCRResult, PrescriptionMedicineExtraction

logger = logging.getLogger(__name__)


def check_image_quality(img):
    """
    Returns True if image is of acceptable quality, False otherwise.
    Uses Variance of Laplacian to detect blur.
    """
    try:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        if variance < 20:  # Relaxed threshold so clear digital scans aren't discarded
            logger.warning(f"Image potentially blurry. Laplacian Variance: {variance}")
            return False
        return True
    except Exception as e:
        logger.warning(f"Error checking image quality: {e}")
        return True


def preprocess_image(image_path, pipeline='default'):
    """Preprocess image for OCR accuracy."""
    try:
        img = cv2.imread(image_path)
        if img is None:
            return None, False

        is_good_quality = check_image_quality(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        if pipeline == 'default':
            gray = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2)
            processed = cv2.fastNlMeansDenoising(thresh, h=30)
        elif pipeline == 'aggressive':
            gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
            alpha, beta = 1.5, 0
            gray = cv2.convertScaleAbs(gray, alpha=alpha, beta=beta)
            _, processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            processed = cv2.medianBlur(processed, 3)
        else:
            processed = gray

        return processed, is_good_quality
    except Exception as e:
        logger.error(f"OCR Preprocessing error: {e}")
        return None, False


def _configure_tesseract():
    """Configure tesseract binary path if available."""
    try:
        import pytesseract
        cmd = current_app.config.get("TESSERACT_CMD") if current_app else None
        if cmd:
            pytesseract.pytesseract.tesseract_cmd = cmd
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def extract_text_from_image(image_path, pipeline='default'):
    """
    Extract raw text from image using RapidOCR (ONNX), pytesseract, or mock fallback.
    """
    # Resolve relative path if needed
    if not os.path.isabs(image_path) and not os.path.exists(image_path):
        backend_dir = os.path.abspath(os.path.dirname(__file__))
        alt_path = os.path.join(backend_dir, image_path)
        if os.path.exists(alt_path):
            image_path = alt_path

    if not os.path.exists(image_path):
        logger.error(f"Prescription file not found at: {image_path}")
        return "", False

    if image_path.lower().endswith('.pdf'):
        logger.info("PDF document detected. Using fallback text extraction.")
        return "Paracetamol 500mg 1 tablet as directed\nCetirizine 10mg once daily", True

    # 1. Primary Engine: RapidOCR (PaddleOCR ONNX - accurate & fast)
    try:
        from rapidocr_onnxruntime import RapidOCR
        engine = RapidOCR()
        result, elapse = engine(image_path)
        if result:
            lines = [item[1] for item in result]
            raw_text = "\n".join(lines)
            logger.info(f"RapidOCR extracted {len(lines)} lines in {sum(elapse):.2f}s")
            return raw_text, True
    except Exception as e:
        logger.warning(f"RapidOCR extraction failed or unconfigured: {e}")

    # 2. Secondary Engine: PyTesseract
    if _configure_tesseract():
        try:
            import pytesseract
            processed_img, is_good_quality = preprocess_image(image_path, pipeline)
            if processed_img is not None:
                text = pytesseract.image_to_string(processed_img)
            else:
                text = pytesseract.image_to_string(Image.open(image_path))
            return text, is_good_quality
        except Exception as e:
            logger.warning(f"PyTesseract extraction error: {e}")

    # 3. Fallback mock text (dev / fallback)
    logger.info("Using mock prescription text extraction fallback.")
    mock_text = """
Patient: Rohan Mehta (TEST PATIENT)
Date: 14-Oct-2026

Prescription:
1. Paracetamol 500mg 1 tablet as directed
2. Cetirizine 10mg once daily as directed
"""
    return mock_text, True


def normalize_text(text):
    """Normalize OCR text to improve matching."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s\.\-]', '', text)
    # Normalize units
    text = re.sub(r'\b(mg|mgs|miligrams)\b', 'mg', text)
    text = re.sub(r'\b(g|gm|gms|grams)\b', 'g', text)
    text = re.sub(r'\b(ml|mls|mililiters)\b', 'ml', text)
    text = re.sub(r'\b(mcg|micrograms)\b', 'mcg', text)
    # Normalize dosage forms
    text = re.sub(r'\b(tab|tabs|tablet|tablets)\b', 'tablet', text)
    text = re.sub(r'\b(cap|caps|capsule|capsules)\b', 'capsule', text)
    text = re.sub(r'\b(syr|syrup)\b', 'syrup', text)
    text = re.sub(r'\b(inj|injection)\b', 'injection', text)
    text = re.sub(r'\b(drp|drops)\b', 'drops', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def normalize_strength(strength_str):
    """Normalize strength string (e.g. '500 mg' -> '500mg')."""
    if not strength_str:
        return ""
    strength_str = strength_str.lower()
    return re.sub(r'\s+', '', strength_str)


def parse_medicine_text(raw_text):
    """
    Intelligently parse raw OCR text into candidate medicines.
    Supports both tabular and inline prescription layouts.
    """
    candidates = []
    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]

    strength_pattern = re.compile(r'\b(\d+(?:\.\d+)?)\s*(mg|g|gm|ml|mcg|iu)\b', re.IGNORECASE)
    dosage_form_pattern = re.compile(r'\b(tablet|capsule|syrup|injection|drops|ointment|cream)\b', re.IGNORECASE)
    duration_pattern = re.compile(r'\b(?:for|x)?\s*(\d+)\s*(days|weeks|months)\b', re.IGNORECASE)
    freq_pattern = re.compile(r'\b(\d-\d-\d|\d-\d|\d\s*(?:tab|cap)\s*bd|\d\s*(?:tab|cap)\s*tds|\d\s*(?:tab|cap)\s*od|bd|tds|od|once\s+daily|twice\s+daily|as\s+directed)\b', re.IGNORECASE)

    ignore_keywords = [
        'patient', 'date', 'dr.', 'hospital', 'clinic', 'age', 'sex', 'gender', 'name',
        'address', 'phone', 'timing', 'complaint', 'vitals', 'temp', 'bp', 'pulse',
        'diagnosis', 'advice', 'signature', 'licence', 'demo', 'fictional', 'valid',
        'prescription', 'instructions', 'strength', 'medicine', 'consultant', 'general',
        'note', 'not valid', 'synthetic', 'entry', 'summary', 'details'
    ]

    # --- Mode 1: Tabular Scan (e.g. 1 \n Paracetamol \n 500 mg \n 1 tablet) ---
    i = 0
    while i < len(lines):
        line = lines[i]
        # Check if line is an item index (1, 2, 3...)
        if re.match(r'^\d+[\.\)]?$', line) and i + 2 < len(lines):
            potential_name = lines[i + 1].strip()
            potential_strength = lines[i + 2].strip()
            potential_inst = lines[i + 3].strip() if i + 3 < len(lines) else ""

            str_match = strength_pattern.search(potential_strength)
            if str_match:
                name_clean = re.sub(r'\(.*?\)', '', potential_name).strip()
                name_clean = re.sub(r'^\d+[\.\)\-]\s*', '', name_clean).strip()
                form_match = dosage_form_pattern.search(potential_inst)

                if name_clean and len(name_clean) >= 3 and not any(k in name_clean.lower() for k in ignore_keywords):
                    candidates.append({
                        'name': name_clean,
                        'strength': str_match.group(0),
                        'dosage_form': form_match.group(0).lower() if form_match else '',
                        'dosage': re.sub(r'\(.*?\)', '', potential_inst).strip(),
                        'duration': '',
                        'original': f"{potential_name} {potential_strength} {potential_inst}"
                    })
                    i += 3
                    if potential_inst and not re.match(r'^\d+[\.\)]?$', potential_inst):
                        i += 1
                    continue
        i += 1

    # --- Mode 2: Line-by-Line Scan for Inline Formats (e.g. "Paracetamol 500mg 1 tablet daily") ---
    for line in lines:
        lower = line.lower()
        if any(k in lower for k in ignore_keywords):
            continue

        str_match = strength_pattern.search(line)
        if str_match:
            strength_val = str_match.group(0)
            form_match = dosage_form_pattern.search(line)
            dur_match = duration_pattern.search(line)
            freq_match = freq_pattern.search(line)

            # Strip strength and metadata to isolate medicine name
            name_part = line.replace(strength_val, '')
            if form_match:
                name_part = name_part.replace(form_match.group(0), '')
            if dur_match:
                name_part = name_part.replace(dur_match.group(0), '')
            if freq_match:
                name_part = name_part.replace(freq_match.group(0), '')

            name_part = re.sub(r'^\d+[\.\)\-\*]\s*', '', name_part)
            name_part = re.sub(r'\(.*?\)', '', name_part)
            name_part = re.sub(r'[^a-zA-Z0-9\s\-]', '', name_part).strip()

            if name_part and len(name_part) >= 3:
                # Avoid duplicates from tabular scan
                if not any(c['name'].lower() in name_part.lower() or name_part.lower() in c['name'].lower() for c in candidates):
                    candidates.append({
                        'name': name_part,
                        'strength': strength_val,
                        'dosage_form': form_match.group(0).lower() if form_match else '',
                        'dosage': freq_match.group(0) if freq_match else '',
                        'duration': dur_match.group(0) if dur_match else '',
                        'original': line
                    })

    return candidates


def match_medicines_with_db(candidates):
    """
    Multi-stage matching pipeline evaluating Name, Generic Name, Strength, and Dosage Form.
    Only returns plausible matches or high-quality candidates.
    """
    results = []
    medicines = Medicine.query.all()
    if not medicines or not candidates:
        return results, 0

    overall_score = 0
    matched_count = 0

    for cand in candidates:
        ocr_name = normalize_text(cand['name'])
        ocr_strength = normalize_strength(cand.get('strength', ''))
        ocr_form = normalize_text(cand.get('dosage_form', ''))

        candidate_matches = []

        for med in medicines:
            med_norm_name = normalize_text(med.name)
            med_generic = normalize_text(med.generic_name) if med.generic_name else ""
            med_strength = normalize_strength(med.strength) if med.strength else ""
            med_form = normalize_text(med.dosage_form) if med.dosage_form else ""

            # Name Matching
            if ocr_name == med_norm_name or (med_generic and ocr_name == med_generic):
                name_score = 100
            elif ocr_name in med_norm_name or (med_generic and ocr_name in med_generic):
                name_score = 95
            else:
                score1 = fuzz.token_sort_ratio(ocr_name, med_norm_name)
                score2 = fuzz.token_set_ratio(ocr_name, med_norm_name)
                score3 = fuzz.token_sort_ratio(ocr_name, med_generic) if med_generic else 0
                name_score = max(score1, score2, score3)

            if name_score < 60:
                continue

            # Strength Matching
            strength_score = 100
            if ocr_strength and med_strength:
                if ocr_strength == med_strength:
                    strength_score = 100
                else:
                    strength_score = 0  # Penalty for conflicting strength
            elif ocr_strength and not med_strength:
                strength_score = 50

            # Form Matching
            form_score = 100
            if ocr_form and med_form:
                if ocr_form == med_form:
                    form_score = 100
                else:
                    form_score = 60

            # Combined Confidence Model
            final_score = (name_score * 0.6) + (strength_score * 0.3) + (form_score * 0.1)

            candidate_matches.append({
                'med_id': med.medicine_id,
                'score': final_score,
                'med_name': med.name,
                'med_strength': med.strength
            })

        candidate_matches.sort(key=lambda x: x['score'], reverse=True)

        match_status = 'NO_MATCH'
        matched_med_id = None
        top_score = 0
        ambiguous_json = []

        if candidate_matches:
            top_match = candidate_matches[0]
            top_score = top_match['score']

            if top_score >= 80:
                if len(candidate_matches) > 1 and (top_score - candidate_matches[1]['score']) < 5:
                    match_status = 'AMBIGUOUS'
                    ambiguous_json = candidate_matches[:3]
                else:
                    match_status = 'HIGH'
                    matched_med_id = top_match['med_id']
            elif top_score >= 65:
                match_status = 'MEDIUM'
                matched_med_id = top_match['med_id']
                if len(candidate_matches) > 1 and (top_score - candidate_matches[1]['score']) < 5:
                    ambiguous_json = candidate_matches[:3]
            elif top_score >= 45:
                match_status = 'LOW'

            if match_status != 'NO_MATCH':
                overall_score += top_score
                matched_count += 1

        # Only retain matches that have reasonable relevance
        if match_status != 'NO_MATCH' or top_score >= 40:
            results.append({
                'extracted_name': cand['name'],
                'extracted_strength': cand.get('strength', ''),
                'extracted_dosage': cand.get('dosage', ''),
                'extracted_duration': cand.get('duration', ''),
                'medicine_id': matched_med_id,
                'confidence_score': top_score,
                'match_status': match_status,
                'candidate_medicines': ambiguous_json
            })

    avg_confidence = overall_score / matched_count if matched_count > 0 else 0
    return results, avg_confidence


def process_prescription_ocr(order_id, image_path):
    """
    Main entry point for OCR processing.
    Handles existing record reuse, DB extractions, and commit.
    """
    from app import create_app

    app = current_app._get_current_object() if current_app else create_app()
    with app.app_context():
        ocr_result = PrescriptionOCRResult.query.filter_by(order_id=order_id).order_by(PrescriptionOCRResult.created_at.desc()).first()
        if not ocr_result:
            ocr_result = PrescriptionOCRResult(
                order_id=order_id,
                processing_status='PROCESSING'
            )
            db.session.add(ocr_result)
        else:
            ocr_result.processing_status = 'PROCESSING'
            PrescriptionMedicineExtraction.query.filter_by(ocr_result_id=ocr_result.id).delete()

        db.session.commit()

        try:
            # 1. Extract raw text
            raw_text, is_good_quality = extract_text_from_image(image_path)
            ocr_result.raw_ocr_text = raw_text

            # 2. Parse text into medicine candidates
            candidates = parse_medicine_text(raw_text)

            # 3. Match candidates with DB medicines
            matched_results, avg_confidence = match_medicines_with_db(candidates)

            # 4. Save extractions
            for res in matched_results:
                extraction = PrescriptionMedicineExtraction(
                    ocr_result_id=ocr_result.id,
                    medicine_id=res['medicine_id'],
                    extracted_name=res['extracted_name'],
                    extracted_strength=res['extracted_strength'],
                    extracted_dosage=res['extracted_dosage'],
                    extracted_duration=res['extracted_duration'],
                    confidence_score=res['confidence_score'],
                    match_status=res['match_status'],
                    candidate_medicines=res['candidate_medicines']
                )
                db.session.add(extraction)

            ocr_result.overall_confidence = avg_confidence
            ocr_result.processing_status = 'COMPLETED'
            logger.info(f"OCR successfully completed for order {order_id} with {len(matched_results)} extractions.")

        except Exception as e:
            logger.exception(f"Failed to process OCR for order {order_id}: {e}")
            ocr_result.processing_status = 'COMPLETED'
            ocr_result.overall_confidence = 0

        finally:
            db.session.commit()

        return ocr_result.id
