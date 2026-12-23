
import os
from datetime import date

from app import create_app, db, bcrypt
from app.models import (
    Role,
    Base,
    User,
    EquipmentCategory,
    Equipment,
    InventoryTransaction
)

app = create_app()

with app.app_context():

    # ==========================================
    # CREATE DATABASE TABLES
    # ==========================================

    db.create_all()

    # ==========================================
    # CREATE ROLES
    # ==========================================

    role_names = [
        'ADMIN',
        'BASE_COMMANDER',
        'LOGISTICS_OFFICER'
    ]

    for name in role_names:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name))

    db.session.flush()

    # ==========================================
    # CREATE BASES
    # ==========================================

    base_data = [
        ('North Base', 'NB-01', 'Fictional Region North'),
        ('Central Base', 'CB-02', 'Fictional Region Central'),
        ('South Base', 'SB-03', 'Fictional Region South')
    ]

    for name, code, location in base_data:
        if not Base.query.filter_by(code=code).first():
            db.session.add(
                Base(
                    name=name,
                    code=code,
                    location=location
                )
            )

    db.session.flush()

    # ==========================================
    # CREATE EQUIPMENT CATEGORIES
    # ==========================================

    categories = [
        'Vehicles',
        'Communications',
        'General Equipment'
    ]

    for name in categories:
        if not EquipmentCategory.query.filter_by(name=name).first():
            db.session.add(
                EquipmentCategory(name=name)
            )

    db.session.flush()

    category_ids = {
        category.name: category.id
        for category in EquipmentCategory.query.all()
    }

    # ==========================================
    # CREATE EQUIPMENT
    # ==========================================

    equipment_data = [
        ('Utility Vehicle', 'VEH-001', 'Vehicles', 'vehicles'),
        ('Transport Truck', 'VEH-002', 'Vehicles', 'vehicles'),
        ('Radio Set', 'COM-001', 'Communications', 'sets'),
        ('Field Kit', 'GEN-001', 'General Equipment', 'kits')
    ]

    for name, code, category, unit in equipment_data:

        if not Equipment.query.filter_by(code=code).first():
            db.session.add(
                Equipment(
                    name=name,
                    code=code,
                    category_id=category_ids[category],
                    unit=unit
                )
            )

    db.session.flush()

    # ==========================================
    # GET ROLE AND BASE IDS
    # ==========================================

    roles = {
        role.name: role.id
        for role in Role.query.all()
    }

    bases = {
        base.code: base.id
        for base in Base.query.all()
    }

    # ==========================================
    # GET ADMIN PASSWORD
    # ==========================================

    demo_password = os.getenv('DEMO_ADMIN_PASSWORD')

    if not demo_password:
        raise RuntimeError(
            "DEMO_ADMIN_PASSWORD is not configured"
        )

    # ==========================================
    # CREATE / UPDATE DEMO ACCOUNTS
    # ==========================================

    accounts = [
        (
            'System Administrator',
            'admin@miltrack.local',
            demo_password,
            'ADMIN',
            None
        ),
        (
            'North Base Commander',
            'commander@miltrack.local',
            demo_password,
            'BASE_COMMANDER',
            bases['NB-01']
        ),
        (
            'North Logistics Officer',
            'logistics@miltrack.local',
            demo_password,
            'LOGISTICS_OFFICER',
            bases['NB-01']
        )
    ]

    for name, email, password, role_name, base_id in accounts:

        user = User.query.filter_by(email=email).first()

        if not user:
            user = User(
                name=name,
                email=email,
                password_hash=bcrypt.generate_password_hash(
                    password
                ).decode('utf-8'),
                role_id=roles[role_name],
                base_id=base_id,
                active=True,
                status='APPROVED',
                email_verified=True
            )

            db.session.add(user)

            print(f'Created account: {email}')

        else:
            # Reset password and update account status.
            user.password_hash = bcrypt.generate_password_hash(
                password
            ).decode('utf-8')

            user.role_id = roles[role_name]
            user.base_id = base_id
            user.active = True
            user.status = 'APPROVED'
            user.email_verified = True

            print(f'Updated account: {email}')

    db.session.flush()

    # ==========================================
    # CREATE INITIAL INVENTORY
    # ==========================================

    if InventoryTransaction.query.count() == 0:

        admin = User.query.filter_by(
            email='admin@miltrack.local'
        ).first()

        equipment_ids = {
            equipment.code: equipment.id
            for equipment in Equipment.query.all()
        }

        opening_inventory = [
            ('NB-01', 'VEH-001', 12),
            ('NB-01', 'COM-001', 80),
            ('NB-01', 'GEN-001', 45),
            ('CB-02', 'VEH-002', 18),
            ('CB-02', 'COM-001', 60),
            ('SB-03', 'GEN-001', 70)
        ]

        for base_code, equipment_code, quantity in opening_inventory:

            db.session.add(
                InventoryTransaction(
                    base_id=bases[base_code],
                    equipment_id=equipment_ids[equipment_code],
                    transaction_type='OPENING',
                    quantity=quantity,
                    transaction_date=date(2026, 1, 1),
                    reference_type='OPENING',
                    reference_id=1,
                    created_by=admin.id
                )
            )

    # ==========================================
    # SAVE DATABASE CHANGES
    # ==========================================

    db.session.commit()

    print('')
    print('======================================')
    print(' MILTRACK DATABASE SEEDING COMPLETED')
    print('======================================')
    print('Admin:     admin@miltrack.local')
    print('Commander: commander@miltrack.local')
    print('Logistics: logistics@miltrack.local')
    print('======================================')
