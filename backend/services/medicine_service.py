import os
from datetime import datetime, timedelta

from werkzeug.utils import secure_filename

from errors import NotFoundError, ValidationError
from models import db
from models.batch import MedicineBatch
from models.medicine import Company, Medicine

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'avif'}


def _allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


class MedicineService:
    @classmethod
    def list_medicines(cls, name_filter: str | None = None, company_filter: str | None = None, expiring_soon: bool = False) -> list[dict]:
        query = Medicine.query.join(Company)

        if name_filter:
            query = query.filter(Medicine.name.ilike(f'%{name_filter}%'))

        if company_filter:
            query = query.filter(Company.name.ilike(f'%{company_filter}%'))

        if expiring_soon:
            threshold_date = datetime.now().date() + timedelta(days=30)
            query = query.filter(Medicine.exp_date <= threshold_date)

        medicines = query.all()
        return [med.to_dict() for med in medicines]

    @classmethod
    def get_medicine(cls, medicine_id: int) -> dict:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')
        return medicine.to_dict()

    @classmethod
    def create_medicine(cls, data: dict) -> tuple[dict, int]:
        required_fields = ['name', 'batch_no', 'mfg_date', 'exp_date', 'quantity', 'price']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f'Missing required field: {field}')

        company_id = None
        if 'company_id' in data and data['company_id']:
            company = Company.query.get(data['company_id'])
            if not company:
                raise NotFoundError('Company not found')
            company_id = company.company_id
        elif 'company_name' in data and data['company_name']:
            company_name = data['company_name'].strip()
            company = Company.query.filter_by(name=company_name).first()
            if not company:
                company = Company(name=company_name)
                db.session.add(company)
                db.session.flush()
            company_id = company.company_id
        else:
            raise ValidationError('Either company_id or company_name is required')

        existing_medicine = Medicine.query.filter(Medicine.name.ilike(data['name'].strip())).first()

        parsed_mfg = datetime.strptime(data['mfg_date'], '%Y-%m-%d').date() if data.get('mfg_date') else None
        parsed_exp = datetime.strptime(data['exp_date'], '%Y-%m-%d').date() if data.get('exp_date') else None
        add_qty = int(data['quantity'])

        if existing_medicine:
            existing_batch = MedicineBatch.query.filter_by(
                medicine_id=existing_medicine.medicine_id,
                batch_no=data['batch_no'].strip()
            ).first()

            if existing_batch:
                existing_batch.quantity += add_qty
                if parsed_exp:
                    existing_batch.exp_date = parsed_exp
                if parsed_mfg:
                    existing_batch.mfg_date = parsed_mfg
                existing_batch.status = 'ACTIVE'
            else:
                new_batch = MedicineBatch(
                    medicine_id=existing_medicine.medicine_id,
                    batch_no=data['batch_no'].strip(),
                    mfg_date=parsed_mfg,
                    exp_date=parsed_exp,
                    quantity=add_qty,
                    status='ACTIVE'
                )
                db.session.add(new_batch)

            existing_medicine.quantity += add_qty
            if 'price' in data and data['price']:
                existing_medicine.price = data['price']

            if parsed_exp and (not existing_medicine.exp_date or parsed_exp < existing_medicine.exp_date):
                existing_medicine.exp_date = parsed_exp
                existing_medicine.batch_no = data['batch_no'].strip()

            db.session.commit()
            return {
                'message': f'New stock batch {data["batch_no"]} added successfully for {existing_medicine.name}',
                'medicine_id': existing_medicine.medicine_id,
                'total_quantity': existing_medicine.quantity,
                'is_existing_medicine': True
            }, 201

        new_medicine = Medicine(
            name=data['name'].strip(),
            company_id=company_id,
            batch_no=data['batch_no'].strip(),
            mfg_date=parsed_mfg,
            exp_date=parsed_exp,
            quantity=add_qty,
            min_stock=data.get('min_stock', 10),
            price=data['price'],
            category=data.get('category', 'Uncategorized'),
            generic_name=data.get('generic_name'),
            dosage_form=data.get('dosage_form'),
            strength=data.get('strength'),
            product_type=data.get('product_type', 'OTC'),
            description=data.get('description'),
            image_url=data.get('image_url')
        )
        db.session.add(new_medicine)
        db.session.flush()

        initial_batch = MedicineBatch(
            medicine_id=new_medicine.medicine_id,
            batch_no=new_medicine.batch_no,
            mfg_date=new_medicine.mfg_date,
            exp_date=new_medicine.exp_date,
            quantity=new_medicine.quantity,
            status='ACTIVE'
        )
        db.session.add(initial_batch)
        db.session.commit()

        return {
            'message': 'Medicine created successfully',
            'medicine_id': new_medicine.medicine_id
        }, 201

    @classmethod
    def get_batches(cls, medicine_id: int) -> list[dict]:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')

        batches = MedicineBatch.query.filter_by(medicine_id=medicine_id).order_by(MedicineBatch.exp_date.asc()).all()
        return [{
            'batch_id': b.batch_id,
            'batch_no': b.batch_no,
            'mfg_date': b.mfg_date.isoformat() if b.mfg_date else None,
            'exp_date': b.exp_date.isoformat() if b.exp_date else None,
            'quantity': b.quantity,
            'status': b.status
        } for b in batches]

    @classmethod
    def add_batch(cls, medicine_id: int, data: dict) -> tuple[dict, int]:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')

        required = ['batch_no', 'exp_date', 'quantity']
        for field in required:
            if field not in data:
                raise ValidationError(f'Missing required field: {field}')

        parsed_mfg = datetime.strptime(data['mfg_date'], '%Y-%m-%d').date() if data.get('mfg_date') else None
        parsed_exp = datetime.strptime(data['exp_date'], '%Y-%m-%d').date()
        add_qty = int(data['quantity'])

        batch = MedicineBatch.query.filter_by(medicine_id=medicine_id, batch_no=data['batch_no'].strip()).first()
        if batch:
            batch.quantity += add_qty
            batch.exp_date = parsed_exp
            if parsed_mfg:
                batch.mfg_date = parsed_mfg
            batch.status = 'ACTIVE'
        else:
            batch = MedicineBatch(
                medicine_id=medicine_id,
                batch_no=data['batch_no'].strip(),
                mfg_date=parsed_mfg,
                exp_date=parsed_exp,
                quantity=add_qty,
                status='ACTIVE'
            )
            db.session.add(batch)

        medicine.quantity += add_qty
        if parsed_exp < medicine.exp_date:
            medicine.exp_date = parsed_exp
            medicine.batch_no = batch.batch_no

        db.session.commit()
        return {
            'message': f'Batch {batch.batch_no} added successfully. Total stock is now {medicine.quantity}.',
            'batch_id': batch.batch_id,
            'total_quantity': medicine.quantity
        }, 201

    @classmethod
    def update_medicine(cls, medicine_id: int, data: dict) -> None:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')

        if 'name' in data:
            medicine.name = data['name']

        if 'company_id' in data and data['company_id']:
            company = Company.query.get(data['company_id'])
            if not company:
                raise NotFoundError('Company not found')
            medicine.company_id = data['company_id']
        elif 'company_name' in data and data['company_name']:
            company_name = data['company_name'].strip()
            company = Company.query.filter_by(name=company_name).first()
            if not company:
                company = Company(name=company_name)
                db.session.add(company)
                db.session.flush()
            medicine.company_id = company.company_id

        if 'batch_no' in data:
            medicine.batch_no = data['batch_no']
        if 'mfg_date' in data and data['mfg_date']:
            medicine.mfg_date = datetime.strptime(data['mfg_date'], '%Y-%m-%d').date()
        if 'exp_date' in data and data['exp_date']:
            medicine.exp_date = datetime.strptime(data['exp_date'], '%Y-%m-%d').date()
        if 'quantity' in data:
            medicine.quantity = data['quantity']
        if 'min_stock' in data:
            medicine.min_stock = data['min_stock']
        if 'price' in data:
            medicine.price = data['price']
        if 'category' in data:
            medicine.category = data['category']
        if 'generic_name' in data:
            medicine.generic_name = data['generic_name']
        if 'dosage_form' in data:
            medicine.dosage_form = data['dosage_form']
        if 'strength' in data:
            medicine.strength = data['strength']
        if 'product_type' in data:
            medicine.product_type = data['product_type']
        if 'description' in data:
            medicine.description = data['description']
        if 'image_url' in data:
            medicine.image_url = data['image_url']

        db.session.commit()

    @classmethod
    def upload_image(cls, medicine_id: int, file) -> str:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')

        if not file or not getattr(file, 'filename', ''):
            raise ValidationError('No image file provided')

        if not _allowed_file(file.filename):
            raise ValidationError('Invalid file type. Allowed: PNG, JPG, JPEG, WEBP, AVIF')

        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = secure_filename(f"medicine_{medicine_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}")

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        upload_dir = os.path.join(base_dir, 'static', 'uploads', 'medicines')
        os.makedirs(upload_dir, exist_ok=True)

        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        image_url = f"/uploads/medicines/{filename}"

        if medicine.image_url and medicine.image_url.startswith('/uploads/medicines/'):
            old_filename = medicine.image_url.split('/')[-1]
            old_file_path = os.path.join(upload_dir, old_filename)
            if os.path.exists(old_file_path):
                try:
                    os.remove(old_file_path)
                except Exception:
                    pass

        medicine.image_url = image_url
        db.session.commit()
        return image_url

    @classmethod
    def delete_medicine(cls, medicine_id: int) -> None:
        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError('Medicine not found')
        db.session.delete(medicine)
        db.session.commit()

    @classmethod
    def get_low_stock_medicines(cls) -> list[dict]:
        medicines = Medicine.query.filter(
            Medicine.quantity <= Medicine.min_stock
        ).join(Company).all()

        return [{
            'medicine_id': med.medicine_id,
            'name': med.name,
            'company': med.company.name if med.company else 'N/A',
            'quantity': med.quantity,
            'min_stock': med.min_stock,
            'reorder_needed': med.quantity <= med.min_stock
        } for med in medicines]

    @classmethod
    def get_catalog_products(cls, filters: dict) -> dict:
        search = filters.get('search', '')
        product_type = filters.get('type')
        category = filters.get('category')
        company_id = filters.get('company')
        min_price = filters.get('min_price')
        max_price = filters.get('max_price')
        sort_by = filters.get('sort', 'name')
        page = filters.get('page', 1)
        per_page = filters.get('per_page', 20)

        query = Medicine.query.join(Company).filter(
            Medicine.quantity > 0,
            Medicine.exp_date > datetime.now().date()
        )

        if search:
            query = query.filter(
                db.or_(
                    Medicine.name.ilike(f'%{search}%'),
                    Medicine.generic_name.ilike(f'%{search}%'),
                    Company.name.ilike(f'%{search}%'),
                    Medicine.description.ilike(f'%{search}%')
                )
            )

        if product_type and product_type in ['OTC', 'Rx']:
            query = query.filter(Medicine.product_type == product_type)

        if category:
            query = query.filter(Medicine.category == category)

        if company_id:
            query = query.filter(Medicine.company_id == company_id)

        if min_price is not None:
            query = query.filter(Medicine.price >= min_price)

        if max_price is not None:
            query = query.filter(Medicine.price <= max_price)

        if sort_by == 'price_asc':
            query = query.order_by(Medicine.price.asc())
        elif sort_by == 'price_desc':
            query = query.order_by(Medicine.price.desc())
        else:
            query = query.order_by(Medicine.name.asc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        medicines = pagination.items

        result = [
            {
                'medicine_id': med.medicine_id,
                'name': med.name,
                'generic_name': med.generic_name,
                'category': med.category,
                'dosage_form': med.dosage_form,
                'strength': med.strength,
                'company': med.company.name if med.company else '',
                'company_id': med.company_id,
                'price': float(med.price or 0),
                'product_type': med.product_type,
                'description': med.description,
                'image_url': med.image_url,
                'in_stock': med.quantity > 0,
                'available_quantity': med.quantity if med.quantity <= 100 else 100,
                'requires_prescription': med.product_type == 'Rx'
            }
            for med in medicines
        ]

        return {
            'products': result,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }

    @classmethod
    def get_catalog_product(cls, medicine_id: int) -> dict:
        med = Medicine.query.get(medicine_id)
        if not med:
            raise NotFoundError('Product not found')

        return {
            'medicine_id': med.medicine_id,
            'name': med.name,
            'generic_name': med.generic_name,
            'category': med.category,
            'dosage_form': med.dosage_form,
            'strength': med.strength,
            'company': med.company.name if med.company else '',
            'company_id': med.company_id,
            'price': float(med.price or 0),
            'product_type': med.product_type,
            'description': med.description,
            'image_url': med.image_url,
            'in_stock': med.quantity > 0,
            'available_quantity': med.quantity,
            'requires_prescription': med.product_type == 'Rx'
        }

    @classmethod
    def get_featured_catalog_products(cls, limit: int = 8) -> list[dict]:
        medicines = Medicine.query.join(Company).filter(
            Medicine.quantity > 0,
            Medicine.exp_date > datetime.now().date()
        ).order_by(Medicine.medicine_id.desc()).limit(limit).all()

        return [
            {
                'medicine_id': med.medicine_id,
                'name': med.name,
                'generic_name': med.generic_name,
                'category': med.category,
                'dosage_form': med.dosage_form,
                'strength': med.strength,
                'company': med.company.name if med.company else '',
                'company_id': med.company_id,
                'price': float(med.price or 0),
                'product_type': med.product_type,
                'description': med.description,
                'image_url': med.image_url,
                'in_stock': med.quantity > 0,
                'available_quantity': med.quantity if med.quantity <= 100 else 100,
                'requires_prescription': med.product_type == 'Rx'
            }
            for med in medicines
        ]

    @classmethod
    def get_catalog_categories(cls) -> list[dict]:
        categories = db.session.query(
            Medicine.category,
            db.func.count(Medicine.medicine_id).label('count')
        ).filter(
            Medicine.category.isnot(None),
            Medicine.quantity > 0,
            Medicine.exp_date > datetime.now().date()
        ).group_by(Medicine.category).all()

        return [{'name': cat, 'count': count} for cat, count in categories if cat]

    @classmethod
    def get_search_suggestions(cls, query_str: str, limit: int = 5) -> list[dict]:
        if not query_str:
            return []
        medicines = Medicine.query.filter(
            Medicine.name.ilike(f'%{query_str}%'),
            Medicine.quantity > 0,
            Medicine.exp_date > datetime.now().date()
        ).limit(limit).all()

        return [
            {
                'medicine_id': m.medicine_id,
                'name': m.name,
                'category': m.category,
                'price': float(m.price or 0)
            }
            for m in medicines
        ]

    @classmethod
    def check_availability(cls, items: list[dict]) -> dict:
        results = []
        all_available = True
        for item in items:
            med = Medicine.query.get(item.get('medicine_id'))
            if not med:
                results.append({'medicine_id': item.get('medicine_id'), 'available': False, 'message': 'Medicine not found'})
                all_available = False
                continue
            requested_qty = item.get('quantity', 1)
            available = med.quantity >= requested_qty and (not med.exp_date or med.exp_date > datetime.now().date())
            if not available:
                all_available = False
            results.append({
                'medicine_id': med.medicine_id,
                'name': med.name,
                'available': available,
                'available_quantity': med.quantity
            })
        return {'all_available': all_available, 'items': results}

