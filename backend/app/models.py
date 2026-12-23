
from datetime import datetime, timezone
from . import db


def now():
    return datetime.now(timezone.utc)


# ==================================================
# ROLE MODEL
# ==================================================

class Role(db.Model):
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)


# ==================================================
# MILITARY BASE MODEL
# ==================================================

class Base(db.Model):
    __tablename__ = 'bases'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)


# ==================================================
# USER MODEL
# ==================================================

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    # Nullable because public registrations have no role
    # until an administrator approves them.
    role_id = db.Column(
        db.Integer,
        db.ForeignKey('roles.id'),
        nullable=True
    )

    # Base is assigned by the administrator during approval.
    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=True
    )

    # Account activation / suspension
    active = db.Column(db.Boolean, default=True, nullable=False)

    # Account approval status:
    # PENDING, APPROVED, REJECTED
    # Existing accounts remain APPROVED by default.
    status = db.Column(
        db.String(20),
        default='APPROVED',
        nullable=False,
        index=True
    )

    # Email verification
    # Existing accounts remain verified by default.
    email_verified = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    role = db.relationship('Role')
    base = db.relationship('Base')

    verification_tokens = db.relationship(
        'EmailVerificationToken',
        back_populates='user',
        cascade='all, delete-orphan'
    )


# ==================================================
# EMAIL VERIFICATION TOKEN MODEL
# ==================================================

class EmailVerificationToken(db.Model):
    __tablename__ = 'email_verification_tokens'

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    # SHA-256 hash only. Never store the original token.
    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    used_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship(
        'User',
        back_populates='verification_tokens'
    )


# ==================================================
# EQUIPMENT CATEGORY MODEL
# ==================================================

class EquipmentCategory(db.Model):
    __tablename__ = 'equipment_categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


# ==================================================
# EQUIPMENT MODEL
# ==================================================

class Equipment(db.Model):
    __tablename__ = 'equipment'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(40), unique=True, nullable=False)

    category_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment_categories.id'),
        nullable=False
    )

    unit = db.Column(db.String(30), default='units', nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)

    category = db.relationship('EquipmentCategory')


# ==================================================
# PURCHASE MODEL
# ==================================================

class Purchase(db.Model):
    __tablename__ = 'purchases'

    id = db.Column(db.Integer, primary_key=True)

    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False
    )

    equipment_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment.id'),
        nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    supplier_reference = db.Column(db.String(160))
    remarks = db.Column(db.Text)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    base = db.relationship('Base')
    equipment = db.relationship('Equipment')
    creator = db.relationship('User')


# ==================================================
# TRANSFER MODEL
# ==================================================

class Transfer(db.Model):
    __tablename__ = 'transfers'

    id = db.Column(db.Integer, primary_key=True)

    source_base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False
    )

    destination_base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False
    )

    equipment_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment.id'),
        nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    transfer_date = db.Column(db.Date, nullable=False)
    reference = db.Column(db.String(100), unique=True, nullable=False)

    status = db.Column(
        db.String(20),
        default='COMPLETED',
        nullable=False
    )

    remarks = db.Column(db.Text)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    source = db.relationship('Base', foreign_keys=[source_base_id])
    destination = db.relationship('Base', foreign_keys=[destination_base_id])
    equipment = db.relationship('Equipment')
    creator = db.relationship('User')


# ==================================================
# ASSIGNMENT MODEL
# ==================================================

class Assignment(db.Model):
    __tablename__ = 'assignments'

    id = db.Column(db.Integer, primary_key=True)

    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False
    )

    equipment_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment.id'),
        nullable=False
    )

    personnel_id = db.Column(db.String(80), nullable=False)
    personnel_name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    assignment_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date)

    status = db.Column(
        db.String(20),
        default='ACTIVE',
        nullable=False
    )

    remarks = db.Column(db.Text)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    base = db.relationship('Base')
    equipment = db.relationship('Equipment')
    creator = db.relationship('User')


# ==================================================
# EXPENDITURE MODEL
# ==================================================

class Expenditure(db.Model):
    __tablename__ = 'expenditures'

    id = db.Column(db.Integer, primary_key=True)

    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False
    )

    equipment_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment.id'),
        nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    expenditure_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(160), nullable=False)
    reference = db.Column(db.String(100))
    remarks = db.Column(db.Text)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    base = db.relationship('Base')
    equipment = db.relationship('Equipment')
    creator = db.relationship('User')


# ==================================================
# INVENTORY TRANSACTION MODEL
# ==================================================

class InventoryTransaction(db.Model):
    __tablename__ = 'inventory_transactions'

    id = db.Column(db.Integer, primary_key=True)

    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id'),
        nullable=False,
        index=True
    )

    equipment_id = db.Column(
        db.Integer,
        db.ForeignKey('equipment.id'),
        nullable=False,
        index=True
    )

    transaction_type = db.Column(db.String(30), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    transaction_date = db.Column(db.Date, nullable=False)
    reference_type = db.Column(db.String(30), nullable=False)
    reference_id = db.Column(db.Integer, nullable=False)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    base = db.relationship('Base')
    equipment = db.relationship('Equipment')


# ==================================================
# AUDIT LOG MODEL
# ==================================================

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    role = db.Column(db.String(40), nullable=False)
    action = db.Column(db.String(40), nullable=False)
    module = db.Column(db.String(60), nullable=False)
    record_id = db.Column(db.Integer)
    base_id = db.Column(db.Integer, db.ForeignKey('bases.id'))

    details = db.Column(db.JSON, default=dict)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False,
        index=True
    )

    user = db.relationship('User')
    base = db.relationship('Base')


# ==================================================
# USER INVITATION MODEL
# ==================================================

class Invitation(db.Model):
    __tablename__ = 'invitations'

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False, index=True)

    # Store only SHA-256 token hash.
    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    role_id = db.Column(
        db.Integer,
        db.ForeignKey('roles.id'),
        nullable=False
    )

    base_id = db.Column(
        db.Integer,
        db.ForeignKey('bases.id')
    )

    invited_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

    used_at = db.Column(db.DateTime(timezone=True))
    revoked_at = db.Column(db.DateTime(timezone=True))

    role = db.relationship('Role')
    base = db.relationship('Base')
    inviter = db.relationship('User')
