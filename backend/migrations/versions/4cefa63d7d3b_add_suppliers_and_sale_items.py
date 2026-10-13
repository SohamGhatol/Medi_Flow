"""add_suppliers_and_sale_items

Revision ID: 4cefa63d7d3b
Revises: 
Create Date: 2026-10-13 11:28:14.081235

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4cefa63d7d3b'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # 1. Create suppliers table
    op.create_table('suppliers',
        sa.Column('supplier_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('contact', sa.String(length=50), nullable=True),
        sa.Column('email', sa.String(length=120), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('lead_time_days', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('supplier_id')
    )

    # Backfill suppliers from companies using the same IDs so existing purchases stay valid
    op.execute("""
        INSERT INTO suppliers (supplier_id, name, contact, address, lead_time_days, is_active, created_at)
        SELECT company_id, name, contact, address, 5, TRUE, NOW()
        FROM companies
        ON CONFLICT (supplier_id) DO NOTHING;
    """)
    op.execute("SELECT setval(pg_get_serial_sequence('suppliers','supplier_id'), (SELECT COALESCE(MAX(supplier_id),1) FROM suppliers))")

    # Handle orphans: any purchases.supplier_id with no matching supplier
    op.execute("""
        INSERT INTO suppliers (supplier_id, name, is_active, created_at)
        SELECT DISTINCT p.supplier_id, 'Unknown supplier ' || p.supplier_id, TRUE, NOW()
        FROM purchases p
        WHERE p.supplier_id IS NOT NULL
          AND p.supplier_id NOT IN (SELECT supplier_id FROM suppliers)
        ON CONFLICT (supplier_id) DO NOTHING;
    """)

    # Add foreign key from purchases to suppliers
    with op.batch_alter_table('purchases', schema=None) as batch_op:
        batch_op.create_foreign_key('fk_purchases_supplier', 'suppliers', ['supplier_id'], ['supplier_id'])

    # 2. Create sale_items table
    op.create_table('sale_items',
        sa.Column('sale_item_id', sa.Integer(), nullable=False),
        sa.Column('sale_id', sa.Integer(), nullable=False),
        sa.Column('medicine_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('unit_price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('subtotal', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.ForeignKeyConstraint(['medicine_id'], ['medicines.medicine_id'], name='fk_sale_items_medicine'),
        sa.ForeignKeyConstraint(['sale_id'], ['sales.sale_id'], name='fk_sale_items_sale'),
        sa.PrimaryKeyConstraint('sale_item_id')
    )

    # 3. Alter sales table for expand phase (nullable medicine_id, quantity, price, plus cashier_id, payment_method)
    with op.batch_alter_table('sales', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cashier_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('payment_method', sa.String(length=50), nullable=True))
        batch_op.alter_column('customer_name',
               existing_type=sa.VARCHAR(length=100),
               nullable=True)
        batch_op.alter_column('medicine_id',
               existing_type=sa.INTEGER(),
               nullable=True)
        batch_op.alter_column('quantity',
               existing_type=sa.INTEGER(),
               nullable=True)
        batch_op.alter_column('price',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               nullable=True)
        batch_op.create_foreign_key('fk_sales_cashier_id', 'users', ['cashier_id'], ['user_id'])

    # 4. Backfill sale_items from existing sales
    op.execute("""
        INSERT INTO sale_items (sale_id, medicine_id, quantity, unit_price, subtotal)
        SELECT sale_id, medicine_id, quantity, COALESCE(price, 0), COALESCE(total, 0)
        FROM sales
        WHERE medicine_id IS NOT NULL;
    """)

    # 5. Alter sale_batch_allocations: add sale_item_id and backfill it
    with op.batch_alter_table('sale_batch_allocations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('sale_item_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key('fk_sale_batch_allocations_sale_item_id', 'sale_items', ['sale_item_id'], ['sale_item_id'])

    op.execute("""
        UPDATE sale_batch_allocations sba
        SET sale_item_id = si.sale_item_id
        FROM sale_items si
        WHERE sba.sale_id = si.sale_id;
    """)


def downgrade():
    with op.batch_alter_table('sale_batch_allocations', schema=None) as batch_op:
        batch_op.drop_constraint('fk_sale_batch_allocations_sale_item_id', type_='foreignkey')
        batch_op.drop_column('sale_item_id')

    with op.batch_alter_table('sales', schema=None) as batch_op:
        batch_op.drop_constraint('fk_sales_cashier_id', type_='foreignkey')
        batch_op.alter_column('price',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               nullable=False)
        batch_op.alter_column('quantity',
               existing_type=sa.INTEGER(),
               nullable=False)
        batch_op.alter_column('medicine_id',
               existing_type=sa.INTEGER(),
               nullable=False)
        batch_op.alter_column('customer_name',
               existing_type=sa.VARCHAR(length=100),
               nullable=False)
        batch_op.drop_column('payment_method')
        batch_op.drop_column('cashier_id')

    op.drop_table('sale_items')

    with op.batch_alter_table('purchases', schema=None) as batch_op:
        batch_op.drop_constraint('fk_purchases_supplier', type_='foreignkey')

    op.drop_table('suppliers')
