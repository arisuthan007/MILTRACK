
"""Create complete MILTRACK database schema."""

from alembic import op
import sqlalchemy as sa

revision = 'b7dc1e707182'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    # 1. Roles
    op.create_table(
        'roles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(40), nullable=False, unique=True)
    )

    # 2. Military bases
    op.create_table(
        'bases',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('code', sa.String(20), nullable=False, unique=True),
        sa.Column('location', sa.String(150), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False)
    )

    # 3. Equipment categories
    op.create_table(
        'equipment_categories',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False, unique=True)
    )

    # 4. Users
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('email', sa.String(160), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('role_id', sa.Integer(), nullable=True),
        sa.Column('base_id', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('email_verified', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id']),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id'])
    )

    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_status', 'users', ['status'])

    # 5. Equipment
    op.create_table(
        'equipment',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('code', sa.String(40), nullable=False, unique=True),
        sa.Column('category_id', sa.Integer(), nullable=False),
        sa.Column('unit', sa.String(30), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ['category_id'], ['equipment_categories.id']
        )
    )

    # 6. Email verification tokens
    op.create_table(
        'email_verification_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='CASCADE'
        )
    )

    op.create_index(
        'ix_email_verification_tokens_token_hash',
        'email_verification_tokens',
        ['token_hash'],
        unique=True
    )
    op.create_index(
        'ix_email_verification_tokens_user_id',
        'email_verification_tokens',
        ['user_id']
    )

    # 7. Purchases
    op.create_table(
        'purchases',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('base_id', sa.Integer(), nullable=False),
        sa.Column('equipment_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('purchase_date', sa.Date(), nullable=False),
        sa.Column('supplier_reference', sa.String(160)),
        sa.Column('remarks', sa.Text()),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'])
    )

    # 8. Transfers
    op.create_table(
        'transfers',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source_base_id', sa.Integer(), nullable=False),
        sa.Column('destination_base_id', sa.Integer(), nullable=False),
        sa.Column('equipment_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('transfer_date', sa.Date(), nullable=False),
        sa.Column('reference', sa.String(100), nullable=False, unique=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('remarks', sa.Text()),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['source_base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['destination_base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'])
    )

    # 9. Assignments
    op.create_table(
        'assignments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('base_id', sa.Integer(), nullable=False),
        sa.Column('equipment_id', sa.Integer(), nullable=False),
        sa.Column('personnel_id', sa.String(80), nullable=False),
        sa.Column('personnel_name', sa.String(120), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('assignment_date', sa.Date(), nullable=False),
        sa.Column('return_date', sa.Date()),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('remarks', sa.Text()),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'])
    )

    # 10. Expenditures
    op.create_table(
        'expenditures',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('base_id', sa.Integer(), nullable=False),
        sa.Column('equipment_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('expenditure_date', sa.Date(), nullable=False),
        sa.Column('reason', sa.String(160), nullable=False),
        sa.Column('reference', sa.String(100)),
        sa.Column('remarks', sa.Text()),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'])
    )

    # 11. Inventory transactions
    op.create_table(
        'inventory_transactions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('base_id', sa.Integer(), nullable=False),
        sa.Column('equipment_id', sa.Integer(), nullable=False),
        sa.Column('transaction_type', sa.String(30), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('transaction_date', sa.Date(), nullable=False),
        sa.Column('reference_type', sa.String(30), nullable=False),
        sa.Column('reference_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['equipment_id'], ['equipment.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'])
    )

    op.create_index(
        'ix_inventory_transactions_base_id',
        'inventory_transactions',
        ['base_id']
    )
    op.create_index(
        'ix_inventory_transactions_equipment_id',
        'inventory_transactions',
        ['equipment_id']
    )

    # 12. Audit logs
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(40), nullable=False),
        sa.Column('action', sa.String(40), nullable=False),
        sa.Column('module', sa.String(60), nullable=False),
        sa.Column('record_id', sa.Integer()),
        sa.Column('base_id', sa.Integer()),
        sa.Column('details', sa.JSON()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id'])
    )

    op.create_index(
        'ix_audit_logs_created_at',
        'audit_logs',
        ['created_at']
    )

    # 13. Invitations
    op.create_table(
        'invitations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('email', sa.String(160), nullable=False),
        sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('base_id', sa.Integer()),
        sa.Column('invited_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True)),
        sa.Column('revoked_at', sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id']),
        sa.ForeignKeyConstraint(['base_id'], ['bases.id']),
        sa.ForeignKeyConstraint(['invited_by'], ['users.id'])
    )

    op.create_index('ix_invitations_email', 'invitations', ['email'])


def downgrade():
    op.drop_table('invitations')
    op.drop_index('ix_audit_logs_created_at', table_name='audit_logs')
    op.drop_table('audit_logs')
    op.drop_index(
        'ix_inventory_transactions_equipment_id',
        table_name='inventory_transactions'
    )
    op.drop_index(
        'ix_inventory_transactions_base_id',
        table_name='inventory_transactions'
    )
    op.drop_table('inventory_transactions')
    op.drop_table('expenditures')
    op.drop_table('assignments')
    op.drop_table('transfers')
    op.drop_table('purchases')
    op.drop_index(
        'ix_email_verification_tokens_user_id',
        table_name='email_verification_tokens'
    )
    op.drop_index(
        'ix_email_verification_tokens_token_hash',
        table_name='email_verification_tokens'
    )
    op.drop_table('email_verification_tokens')
    op.drop_table('equipment')
    op.drop_index('ix_users_status', table_name='users')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')
    op.drop_table('equipment_categories')
    op.drop_table('bases')
    op.drop_table('roles')
