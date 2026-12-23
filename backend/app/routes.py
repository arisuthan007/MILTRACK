
import os
import hashlib
import secrets
import smtplib

from email.message import EmailMessage
from datetime import date, datetime, timedelta, timezone
from functools import wraps

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required
)
from sqlalchemy import desc, or_
from sqlalchemy.exc import IntegrityError

from . import db, bcrypt
from .models import (
    Role, Base, User, EquipmentCategory, Equipment, Purchase,
    Transfer, Assignment, Expenditure, InventoryTransaction,
    AuditLog, Invitation, EmailVerificationToken
)

api = Blueprint('api', __name__)

ROLE_ADMIN = 'ADMIN'
ROLE_COMMANDER = 'BASE_COMMANDER'
ROLE_LOGISTICS = 'LOGISTICS_OFFICER'


# ==================================================
# COMMON HELPERS
# ==================================================

def utc_now():
    return datetime.now(timezone.utc)


def current_user():
    ident = get_jwt_identity()
    return db.session.get(User, int(ident)) if ident else None


def access(*roles):
    def deco(fn):
        @wraps(fn)
        @jwt_required()
        def wrapped(*args, **kwargs):
            user = current_user()

            if not user or not user.active:
                return jsonify({
                    'error': 'Account is unavailable'
                }), 401

            if not user.email_verified:
                return jsonify({
                    'error': 'Please verify your email address'
                }), 403

            if user.status != 'APPROVED':
                return jsonify({
                    'error': 'Your account has not been approved'
                }), 403

            if not user.role:
                return jsonify({
                    'error': 'Your account does not have an assigned role'
                }), 403

            if roles and user.role.name not in roles:
                return jsonify({
                    'error': 'Insufficient permissions'
                }), 403

            return fn(*args, **kwargs)

        return wrapped
    return deco


def allowed_base(base_id, user=None):
    user = user or current_user()
    return user.role.name == ROLE_ADMIN or user.base_id == base_id


def scoped_base_query(query, column, user=None):
    user = user or current_user()
    return query if user.role.name == ROLE_ADMIN else query.filter(
        column == user.base_id
    )


def parse_date(value, field):
    try:
        return date.fromisoformat(value)
    except Exception:
        raise ValueError(f'{field} must use YYYY-MM-DD format')


def positive_int(value, field='quantity'):
    try:
        n = int(value)
    except Exception:
        raise ValueError(f'{field} must be a whole number')

    if n <= 0:
        raise ValueError(f'{field} must be greater than zero')

    return n


def audit(action, module, record_id=None, base_id=None, details=None):
    u = current_user()

    db.session.add(
        AuditLog(
            user_id=u.id,
            role=u.role.name,
            action=action,
            module=module,
            record_id=record_id,
            base_id=base_id,
            details=details or {}
        )
    )


def hash_token(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


# ==================================================
# EMAIL VERIFICATION HELPERS
# ==================================================

def send_verification_email(email, name, raw_token):
    frontend_url = os.getenv(
        'FRONTEND_URL',
        'http://localhost:5173'
    ).rstrip('/')

    verification_url = (
        f'{frontend_url}/verify-email?token={raw_token}'
    )

    mail_server = os.getenv('MAIL_SERVER')
    mail_port = int(os.getenv('MAIL_PORT', '587'))
    mail_username = os.getenv('MAIL_USERNAME')
    mail_password = os.getenv('MAIL_PASSWORD')
    sender = os.getenv('MAIL_DEFAULT_SENDER') or mail_username

    if not all([mail_server, mail_username, mail_password, sender]):
        raise RuntimeError('Email SMTP configuration is incomplete')

    message = EmailMessage()
    message['Subject'] = 'Verify your MILTRACK email address'
    message['From'] = sender
    message['To'] = email

    message.set_content(f"""
Hello {name},

Thank you for registering with MILTRACK.

Please verify your email address using the link below:

{verification_url}

This link expires in 30 minutes.

After email verification, your account will remain pending
until an administrator approves your registration.

If you did not register, please ignore this email.

MILTRACK Administration
""")

    if mail_port == 465:
        with smtplib.SMTP_SSL(
            mail_server,
            mail_port,
            timeout=20
        ) as server:
            server.login(mail_username, mail_password)
            server.send_message(message)
    else:
        with smtplib.SMTP(
            mail_server,
            mail_port,
            timeout=20
        ) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(mail_username, mail_password)
            server.send_message(message)


def create_email_verification(user):
    EmailVerificationToken.query.filter_by(
        user_id=user.id,
        used_at=None
    ).update({
        'used_at': utc_now()
    })

    raw_token = secrets.token_urlsafe(32)

    verification = EmailVerificationToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=utc_now() + timedelta(minutes=30)
    )

    db.session.add(verification)
    return raw_token


def find_valid_email_token(raw_token):
    if not raw_token or not isinstance(raw_token, str):
        return None

    verification = EmailVerificationToken.query.filter_by(
        token_hash=hash_token(raw_token)
    ).first()

    if not verification:
        return None

    if verification.used_at:
        return None

    if verification.expires_at <= utc_now():
        return None

    return verification


# ==================================================
# INVITATION HELPERS
# ==================================================

def find_valid_invitation(token):
    if not token or not isinstance(token, str):
        return None

    invitation = Invitation.query.filter_by(
        token_hash=hash_token(token)
    ).first()

    if not invitation:
        return None

    if invitation.used_at or invitation.revoked_at:
        return None

    if invitation.expires_at <= utc_now():
        return None

    return invitation


# ==================================================
# INVENTORY HELPERS
# ==================================================

def stock_totals(base_id, equipment_id, as_of=None):
    q = InventoryTransaction.query.filter_by(
        base_id=base_id,
        equipment_id=equipment_id
    )

    if as_of:
        q = q.filter(
            InventoryTransaction.transaction_date <= as_of
        )

    rows = q.all()
    total = sum(r.quantity for r in rows)

    assigned_q = Assignment.query.filter_by(
        base_id=base_id,
        equipment_id=equipment_id,
        status='ACTIVE'
    )

    assigned = sum(a.quantity for a in assigned_q.all())

    return total, assigned, total - assigned


def record_tx(
    base_id,
    equipment_id,
    kind,
    quantity,
    tx_date,
    ref_type,
    ref_id
):
    db.session.add(
        InventoryTransaction(
            base_id=base_id,
            equipment_id=equipment_id,
            transaction_type=kind,
            quantity=quantity,
            transaction_date=tx_date,
            reference_type=ref_type,
            reference_id=ref_id,
            created_by=current_user().id
        )
    )


# ==================================================
# SERIALIZERS
# ==================================================

def serialize_purchase(p):
    return {
        'id': p.id,
        'base_id': p.base_id,
        'base': p.base.name,
        'equipment_id': p.equipment_id,
        'equipment': p.equipment.name,
        'category': p.equipment.category.name,
        'quantity': p.quantity,
        'date': p.purchase_date.isoformat(),
        'reference': p.supplier_reference,
        'remarks': p.remarks,
        'created_by': p.creator.name
    }


def serialize_transfer(t):
    return {
        'id': t.id,
        'source_base_id': t.source_base_id,
        'source': t.source.name,
        'destination_base_id': t.destination_base_id,
        'destination': t.destination.name,
        'equipment_id': t.equipment_id,
        'equipment': t.equipment.name,
        'quantity': t.quantity,
        'date': t.transfer_date.isoformat(),
        'reference': t.reference,
        'status': t.status,
        'remarks': t.remarks,
        'created_by': t.creator.name
    }


def serialize_assignment(a):
    return {
        'id': a.id,
        'base_id': a.base_id,
        'base': a.base.name,
        'equipment_id': a.equipment_id,
        'equipment': a.equipment.name,
        'personnel_id': a.personnel_id,
        'personnel_name': a.personnel_name,
        'quantity': a.quantity,
        'date': a.assignment_date.isoformat(),
        'return_date': (
            a.return_date.isoformat() if a.return_date else None
        ),
        'status': a.status,
        'remarks': a.remarks
    }


def serialize_expenditure(e):
    return {
        'id': e.id,
        'base_id': e.base_id,
        'base': e.base.name,
        'equipment_id': e.equipment_id,
        'equipment': e.equipment.name,
        'quantity': e.quantity,
        'date': e.expenditure_date.isoformat(),
        'reason': e.reason,
        'reference': e.reference,
        'remarks': e.remarks
    }


def list_payload(query, serializer):
    page = max(1, int(request.args.get('page', 1)))
    per_page = min(100, max(1, int(request.args.get('per_page', 20))))

    pagination = query.order_by(
        desc(query.column_descriptions[0]['entity'].id)
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return {
        'items': [serializer(x) for x in pagination.items],
        'page': page,
        'per_page': per_page,
        'total': pagination.total,
        'pages': pagination.pages
    }


# ==================================================
# PUBLIC REGISTRATION
# ==================================================

@api.post('/auth/signup')
def signup():
    try:
        data = request.get_json(silent=True) or {}

        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').lower().strip()
        password = data.get('password') or ''

        if not name or len(name) > 120:
            return jsonify({
                'error': 'A valid full name is required'
            }), 400

        if (
            not email
            or len(email) > 160
            or '@' not in email
            or '.' not in email.split('@')[-1]
        ):
            return jsonify({
                'error': 'A valid email address is required'
            }), 400

        if len(password) < 10:
            return jsonify({
                'error': 'Password must contain at least 10 characters'
            }), 400

        if User.query.filter_by(email=email).first():
            return jsonify({
                'error': 'An account with this email already exists'
            }), 409

        user = User(
            name=name,
            email=email,
            password_hash=bcrypt.generate_password_hash(
                password
            ).decode('utf-8'),
            role_id=None,
            base_id=None,
            active=True,
            status='PENDING',
            email_verified=False
        )

        db.session.add(user)
        db.session.flush()

        raw_token = create_email_verification(user)

        db.session.commit()

        try:
            send_verification_email(
                user.email,
                user.name,
                raw_token
            )
        except Exception:
            current_app.logger.exception(
                'MILTRACK verification email could not be sent'
            )

            return jsonify({
                'message': (
                    'Registration was created, but the verification '
                    'email could not be sent. Contact the administrator.'
                ),
                'email': email,
                'email_sent': False
            }), 201

        return jsonify({
            'message': (
                'Registration successful. Check your email to verify '
                'your account. Administrator approval is required '
                'after verification.'
            ),
            'email': email,
            'email_sent': True
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'An account with this email already exists'
        }), 409

    except Exception:
        db.session.rollback()
        current_app.logger.exception('Public signup failed')
        return jsonify({
            'error': 'Registration could not be completed'
        }), 500


@api.get('/auth/verify-email')
def verify_email():
    raw_token = request.args.get('token', '')
    verification = find_valid_email_token(raw_token)

    if not verification:
        return jsonify({
            'error': 'Verification link is invalid, expired or already used'
        }), 400

    user = db.session.get(User, verification.user_id)

    if not user:
        return jsonify({
            'error': 'Account not found'
        }), 404

    if user.email_verified:
        return jsonify({
            'message': 'Email address is already verified'
        })

    verification.used_at = utc_now()
    user.email_verified = True

    db.session.commit()

    return jsonify({
        'message': (
            'Email verified successfully. Your account is now '
            'waiting for administrator approval.'
        ),
        'email_verified': True,
        'status': user.status
    })


@api.post('/auth/resend-verification')
def resend_verification():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').lower().strip()

    if not email:
        return jsonify({
            'error': 'Email address is required'
        }), 400

    user = User.query.filter_by(email=email).first()

    generic_response = {
        'message': (
            'If an unverified account exists, a new verification '
            'email will be sent.'
        )
    }

    if not user or user.email_verified or not user.active:
        return jsonify(generic_response)

    try:
        raw_token = create_email_verification(user)
        db.session.commit()

        send_verification_email(
            user.email,
            user.name,
            raw_token
        )

        return jsonify(generic_response)

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            'Resending verification email failed'
        )
        return jsonify({
            'error': 'Unable to send verification email right now'
        }), 503


# ==================================================
# AUTHENTICATION
# ==================================================

@api.post('/auth/login')
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get('email') or '').lower().strip()
    password = data.get('password') or ''

    user = User.query.filter_by(email=email).first()

    if not user or not bcrypt.check_password_hash(
        user.password_hash,
        password
    ):
        return jsonify({
            'error': 'Invalid email or password'
        }), 401

    if not user.active:
        return jsonify({
            'error': 'Your account is disabled. Contact the administrator.'
        }), 403

    if not user.email_verified:
        return jsonify({
            'error': 'Please verify your email address before logging in.',
            'code': 'EMAIL_NOT_VERIFIED'
        }), 403

    if user.status == 'PENDING':
        return jsonify({
            'error': 'Your account is waiting for administrator approval.',
            'code': 'PENDING_APPROVAL'
        }), 403

    if user.status == 'REJECTED':
        return jsonify({
            'error': 'Your registration was rejected. Contact the administrator.',
            'code': 'REGISTRATION_REJECTED'
        }), 403

    if user.status != 'APPROVED' or not user.role:
        return jsonify({
            'error': 'Your account is not authorized to log in.'
        }), 403

    token = create_access_token(identity=str(user.id))

    return jsonify({
        'access_token': token,
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role.name,
            'base_id': user.base_id,
            'base': user.base.name if user.base else None
        }
    })


@api.post('/auth/logout')
@jwt_required()
def logout():
    return jsonify({
        'message': 'Logged out. Discard the access token on the client.'
    })


@api.get('/auth/me')
@jwt_required()
def me():
    u = current_user()

    if not u:
        return jsonify({
            'error': 'Account not found'
        }), 404

    if (
        not u.active
        or not u.email_verified
        or u.status != 'APPROVED'
        or not u.role
    ):
        return jsonify({
            'error': 'Account is not authorized'
        }), 403

    return jsonify({
        'id': u.id,
        'name': u.name,
        'email': u.email,
        'role': u.role.name,
        'base_id': u.base_id,
        'base': u.base.name if u.base else None
    })


# ==================================================
# INVITATION MANAGEMENT
# ==================================================

@api.post('/invitations')
@access(ROLE_ADMIN)
def invitation_create():
    try:
        data = request.get_json(silent=True) or {}

        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').lower().strip()
        role_name = (data.get('role') or '').strip().upper()
        base_value = data.get('base_id')

        if not name or not email or '@' not in email:
            return jsonify({
                'error': 'Valid name and email are required'
            }), 400

        role = Role.query.filter_by(name=role_name).first()

        if not role:
            return jsonify({
                'error': 'Invalid role'
            }), 400

        if User.query.filter_by(email=email).first():
            return jsonify({
                'error': 'An account with this email already exists'
            }), 409

        if role.name != ROLE_ADMIN:
            if not base_value:
                return jsonify({
                    'error': 'A base must be assigned for this role'
                }), 400

            try:
                base_id = int(base_value)
            except (ValueError, TypeError):
                return jsonify({
                    'error': 'Invalid base ID'
                }), 400

            base = db.session.get(Base, base_id)

            if not base or not base.active:
                return jsonify({
                    'error': 'Invalid or inactive base'
                }), 400
        else:
            base_id = None

        old_invitations = Invitation.query.filter(
            db.func.lower(Invitation.email) == email,
            Invitation.used_at.is_(None),
            Invitation.revoked_at.is_(None)
        ).all()

        for old in old_invitations:
            old.revoked_at = utc_now()

        raw_token = secrets.token_urlsafe(32)

        invitation = Invitation(
            name=name,
            email=email,
            token_hash=hash_token(raw_token),
            role_id=role.id,
            base_id=base_id,
            invited_by=current_user().id,
            expires_at=utc_now() + timedelta(hours=24)
        )

        db.session.add(invitation)
        db.session.flush()

        audit(
            'CREATE',
            'INVITATION',
            invitation.id,
            base_id,
            {'email': email, 'role': role.name}
        )

        db.session.commit()

        frontend_url = os.getenv(
            'FRONTEND_URL',
            'http://localhost:5173'
        ).rstrip('/')

        registration_url = (
            f'{frontend_url}/register?token={raw_token}'
        )

        return jsonify({
            'message': 'Invitation created successfully',
            'invitation': {
                'id': invitation.id,
                'name': invitation.name,
                'email': invitation.email,
                'role': role.name,
                'base_id': invitation.base_id,
                'expires_at': invitation.expires_at.isoformat()
            },
            'registration_url': registration_url
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'Could not create invitation'
        }), 409

    except Exception:
        db.session.rollback()
        current_app.logger.exception('Invitation creation failed')
        return jsonify({
            'error': 'Could not create invitation'
        }), 500


@api.get('/invitations')
@access(ROLE_ADMIN)
def invitations_list():
    invitations = Invitation.query.order_by(
        Invitation.created_at.desc()
    ).all()

    now = utc_now()
    items = []

    for invitation in invitations:
        if invitation.used_at:
            status = 'USED'
        elif invitation.revoked_at:
            status = 'REVOKED'
        elif invitation.expires_at <= now:
            status = 'EXPIRED'
        else:
            status = 'PENDING'

        items.append({
            'id': invitation.id,
            'name': invitation.name,
            'email': invitation.email,
            'role': invitation.role.name,
            'base_id': invitation.base_id,
            'base': invitation.base.name if invitation.base else None,
            'status': status,
            'created_at': invitation.created_at.isoformat(),
            'expires_at': invitation.expires_at.isoformat(),
            'used_at': (
                invitation.used_at.isoformat()
                if invitation.used_at else None
            )
        })

    return jsonify({'items': items})


@api.post('/invitations/<int:invitation_id>/revoke')
@access(ROLE_ADMIN)
def invitation_revoke(invitation_id):
    invitation = db.session.get(Invitation, invitation_id)

    if not invitation:
        return jsonify({
            'error': 'Invitation not found'
        }), 404

    if invitation.used_at:
        return jsonify({
            'error': 'An accepted invitation cannot be revoked'
        }), 409

    if invitation.revoked_at:
        return jsonify({
            'message': 'Invitation is already revoked'
        })

    invitation.revoked_at = utc_now()

    audit(
        'REVOKE',
        'INVITATION',
        invitation.id,
        invitation.base_id,
        {'email': invitation.email}
    )

    db.session.commit()

    return jsonify({
        'message': 'Invitation revoked successfully'
    })


@api.get('/invitations/validate')
def invitation_validate():
    token = request.args.get('token', '')
    invitation = find_valid_invitation(token)

    if not invitation:
        return jsonify({
            'valid': False,
            'error': 'Invitation is invalid, expired, used or revoked'
        }), 400

    return jsonify({
        'valid': True,
        'name': invitation.name,
        'email': invitation.email,
        'role': invitation.role.name,
        'base': invitation.base.name if invitation.base else None,
        'expires_at': invitation.expires_at.isoformat()
    })


@api.post('/invitations/accept')
def invitation_accept():
    try:
        data = request.get_json(silent=True) or {}

        token = data.get('token') or ''
        password = data.get('password') or ''

        if not token:
            return jsonify({
                'error': 'Invitation token is required'
            }), 400

        if len(password) < 10:
            return jsonify({
                'error': 'Password must contain at least 10 characters'
            }), 400

        invitation = find_valid_invitation(token)

        if not invitation:
            return jsonify({
                'error': 'Invitation is invalid, expired, used or revoked'
            }), 400

        if User.query.filter_by(email=invitation.email).first():
            return jsonify({
                'error': 'An account with this email already exists'
            }), 409

        user = User(
            name=invitation.name,
            email=invitation.email,
            password_hash=bcrypt.generate_password_hash(
                password
            ).decode('utf-8'),
            role_id=invitation.role_id,
            base_id=invitation.base_id,
            active=True,
            status='APPROVED',
            email_verified=True
        )

        db.session.add(user)
        db.session.flush()

        invitation.used_at = utc_now()

        db.session.add(
            AuditLog(
                user_id=user.id,
                role=user.role.name,
                action='ACCEPT',
                module='INVITATION',
                record_id=invitation.id,
                base_id=invitation.base_id,
                details={'email': user.email}
            )
        )

        db.session.commit()

        return jsonify({
            'message': 'Account created successfully. You can now log in.',
            'email': user.email
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'Account could not be created. The invitation may already have been used.'
        }), 409

    except Exception:
        db.session.rollback()
        current_app.logger.exception('Invitation acceptance failed')
        return jsonify({
            'error': 'Unable to accept invitation'
        }), 500


# ==================================================
# META
# ==================================================

@api.get('/meta')
@access()
def meta():
    bases = Base.query.filter_by(active=True).all()

    return jsonify({
        'bases': [
            {'id': b.id, 'name': b.name, 'code': b.code}
            for b in bases
        ],
        'equipment': [
            {
                'id': e.id,
                'name': e.name,
                'code': e.code,
                'category': e.category.name,
                'category_id': e.category_id,
                'unit': e.unit
            }
            for e in Equipment.query.filter_by(active=True).all()
        ],
        'categories': [
            {'id': c.id, 'name': c.name}
            for c in EquipmentCategory.query.order_by(
                EquipmentCategory.name
            ).all()
        ]
    })


# ==================================================
# DASHBOARD
# ==================================================

@api.get('/dashboard')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def dashboard():
    u = current_user()

    base_arg = request.args.get('base_id', type=int)
    eq_arg = request.args.get('equipment_id', type=int)

    if u.role.name != ROLE_ADMIN:
        base_arg = u.base_id

    start = (
        parse_date(request.args['start_date'], 'start_date')
        if request.args.get('start_date')
        else date(date.today().year, 1, 1)
    )

    end = (
        parse_date(request.args['end_date'], 'end_date')
        if request.args.get('end_date')
        else date.today()
    )

    if start > end:
        return jsonify({
            'error': 'Start date must not be after end date'
        }), 400

    txq = InventoryTransaction.query.filter(
        InventoryTransaction.transaction_date >= start,
        InventoryTransaction.transaction_date <= end
    )

    if base_arg:
        txq = txq.filter_by(base_id=base_arg)

    if eq_arg:
        txq = txq.filter_by(equipment_id=eq_arg)

    txs = txq.all()

    opening_q = InventoryTransaction.query.filter(
        InventoryTransaction.transaction_date < start
    )

    if base_arg:
        opening_q = opening_q.filter_by(base_id=base_arg)

    if eq_arg:
        opening_q = opening_q.filter_by(equipment_id=eq_arg)

    opening = sum(x.quantity for x in opening_q.all())

    sums = {
        k: sum(
            x.quantity for x in txs
            if x.transaction_type == k
        )
        for k in [
            'PURCHASE',
            'PURCHASE_ADJUSTMENT',
            'TRANSFER_IN'
        ]
    }

    sums['TRANSFER_OUT'] = -sum(
        x.quantity for x in txs
        if x.transaction_type == 'TRANSFER_OUT'
    )

    sums['EXPENDITURE'] = -sum(
        x.quantity for x in txs
        if x.transaction_type == 'EXPENDITURE'
    )

    net = (
        sums['PURCHASE']
        + sums['PURCHASE_ADJUSTMENT']
        + sums['TRANSFER_IN']
        - sums['TRANSFER_OUT']
    )

    closing = opening + net - sums['EXPENDITURE']

    aq = Assignment.query.filter_by(status='ACTIVE')

    if base_arg:
        aq = aq.filter_by(base_id=base_arg)

    if eq_arg:
        aq = aq.filter_by(equipment_id=eq_arg)

    assigned = sum(a.quantity for a in aq.all())

    base_inv = inventory_summary(base_arg, eq_arg)

    by_equipment = {}

    for row in base_inv:
        by_equipment[row['equipment']] = (
            by_equipment.get(row['equipment'], 0)
            + row['closing_balance']
        )

    monthly = {}

    for x in txs:
        if x.transaction_type == 'OPENING':
            continue

        key = x.transaction_date.strftime('%Y-%m')

        monthly.setdefault(key, {
            'month': key,
            'purchases': 0,
            'expenditures': 0,
            'transfers_in': 0,
            'transfers_out': 0
        })

        mapkey = {
            'PURCHASE': 'purchases',
            'PURCHASE_ADJUSTMENT': 'purchases',
            'EXPENDITURE': 'expenditures',
            'TRANSFER_IN': 'transfers_in',
            'TRANSFER_OUT': 'transfers_out'
        }.get(x.transaction_type)

        if mapkey:
            monthly[key][mapkey] += (
                abs(x.quantity)
                if x.transaction_type in [
                    'EXPENDITURE',
                    'TRANSFER_OUT'
                ]
                else x.quantity
            )

    detail = {
        'purchases': [
            {
                'date': x.transaction_date.isoformat(),
                'base': x.base.name,
                'equipment': x.equipment.name,
                'quantity': x.quantity,
                'reference': x.reference_id
            }
            for x in txs
            if x.transaction_type in [
                'PURCHASE',
                'PURCHASE_ADJUSTMENT'
            ]
        ],
        'transfer_in': [
            {
                'date': x.transaction_date.isoformat(),
                'base': x.base.name,
                'equipment': x.equipment.name,
                'quantity': x.quantity,
                'reference': x.reference_id
            }
            for x in txs
            if x.transaction_type == 'TRANSFER_IN'
        ],
        'transfer_out': [
            {
                'date': x.transaction_date.isoformat(),
                'base': x.base.name,
                'equipment': x.equipment.name,
                'quantity': abs(x.quantity),
                'reference': x.reference_id
            }
            for x in txs
            if x.transaction_type == 'TRANSFER_OUT'
        ]
    }

    return jsonify({
        'period': {
            'start_date': start.isoformat(),
            'end_date': end.isoformat()
        },
        'metrics': {
            'opening_balance': opening,
            'purchases': (
                sums['PURCHASE'] + sums['PURCHASE_ADJUSTMENT']
            ),
            'transfer_in': sums['TRANSFER_IN'],
            'transfer_out': sums['TRANSFER_OUT'],
            'net_movement': net,
            'closing_balance': closing,
            'assigned': assigned,
            'expended': sums['EXPENDITURE']
        },
        'net_movement_details': detail,
        'equipment_distribution': [
            {'name': k, 'quantity': v}
            for k, v in by_equipment.items()
        ],
        'monthly_activity': list(monthly.values()),
        'base_inventory': base_inv
    })


# ==================================================
# INVENTORY SUMMARY
# ==================================================

def inventory_summary(base_id=None, equipment_id=None):
    q = InventoryTransaction.query

    if base_id:
        q = q.filter_by(base_id=base_id)

    if equipment_id:
        q = q.filter_by(equipment_id=equipment_id)

    keys = {
        (x.base_id, x.equipment_id)
        for x in q.all()
    }

    result = []

    for bid, eid in keys:
        base = db.session.get(Base, bid)
        eq = db.session.get(Equipment, eid)

        rows = q.filter_by(
            base_id=bid,
            equipment_id=eid
        ).all()

        physical = sum(x.quantity for x in rows)

        assigned = sum(
            a.quantity
            for a in Assignment.query.filter_by(
                base_id=bid,
                equipment_id=eid,
                status='ACTIVE'
            ).all()
        )

        result.append({
            'base_id': bid,
            'base': base.name,
            'equipment_id': eid,
            'equipment': eq.name,
            'category': eq.category.name,
            'opening_balance': sum(
                x.quantity for x in rows
                if x.transaction_type == 'OPENING'
            ),
            'purchases': sum(
                x.quantity for x in rows
                if x.transaction_type in [
                    'PURCHASE',
                    'PURCHASE_ADJUSTMENT'
                ]
            ),
            'transfer_in': sum(
                x.quantity for x in rows
                if x.transaction_type == 'TRANSFER_IN'
            ),
            'transfer_out': -sum(
                x.quantity for x in rows
                if x.transaction_type == 'TRANSFER_OUT'
            ),
            'expended': -sum(
                x.quantity for x in rows
                if x.transaction_type == 'EXPENDITURE'
            ),
            'closing_balance': physical,
            'assigned': assigned,
            'available': physical - assigned,
            'unit': eq.unit
        })

    return sorted(
        result,
        key=lambda x: (x['base'], x['equipment'])
    )


# ==================================================
# PURCHASES
# ==================================================

@api.get('/purchases')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def purchases_list():
    q = Purchase.query

    if current_user().role.name != ROLE_ADMIN:
        q = q.filter_by(base_id=current_user().base_id)

    if (
        request.args.get('base_id', type=int)
        and current_user().role.name == ROLE_ADMIN
    ):
        q = q.filter_by(
            base_id=request.args.get('base_id', type=int)
        )

    if request.args.get('equipment_id', type=int):
        q = q.filter_by(
            equipment_id=request.args.get('equipment_id', type=int)
        )

    if request.args.get('start_date'):
        q = q.filter(
            Purchase.purchase_date >= parse_date(
                request.args['start_date'],
                'start_date'
            )
        )

    if request.args.get('end_date'):
        q = q.filter(
            Purchase.purchase_date <= parse_date(
                request.args['end_date'],
                'end_date'
            )
        )

    return jsonify(list_payload(q, serialize_purchase))


@api.get('/purchases/<int:purchase_id>')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def purchase_detail(purchase_id):
    p = db.session.get(Purchase, purchase_id)

    if not p:
        return jsonify({
            'error': 'Purchase not found'
        }), 404

    if not allowed_base(p.base_id):
        return jsonify({
            'error': 'Access denied'
        }), 403

    return jsonify(serialize_purchase(p))


@api.post('/purchases')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def purchase_create():
    try:
        d = request.get_json() or {}

        bid = int(d['base_id'])
        eid = int(d['equipment_id'])
        qty = positive_int(d.get('quantity'))
        dt = parse_date(d.get('date'), 'date')

        if not allowed_base(bid):
            return jsonify({
                'error': 'You cannot transact for this base'
            }), 403

        if (
            not db.session.get(Equipment, eid)
            or not db.session.get(Base, bid)
        ):
            return jsonify({
                'error': 'Invalid base or equipment'
            }), 400

        p = Purchase(
            base_id=bid,
            equipment_id=eid,
            quantity=qty,
            purchase_date=dt,
            supplier_reference=d.get('reference'),
            remarks=d.get('remarks'),
            created_by=current_user().id
        )

        db.session.add(p)
        db.session.flush()

        record_tx(
            bid, eid, 'PURCHASE', qty, dt,
            'PURCHASE', p.id
        )

        audit(
            'CREATE',
            'PURCHASE',
            p.id,
            bid,
            {'quantity': qty, 'equipment_id': eid}
        )

        db.session.commit()

        return jsonify(serialize_purchase(p)), 201

    except (KeyError, ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'The purchase could not be saved'
        }), 409


@api.put('/purchases/<int:purchase_id>')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def purchase_update(purchase_id):
    p = db.session.get(Purchase, purchase_id)

    if not p:
        return jsonify({
            'error': 'Purchase not found'
        }), 404

    if not allowed_base(p.base_id):
        return jsonify({
            'error': 'Access denied'
        }), 403

    try:
        d = request.get_json() or {}

        new_qty = positive_int(
            d.get('quantity', p.quantity)
        )
        delta = new_qty - p.quantity

        if delta < 0:
            physical, assigned, available = stock_totals(
                p.base_id,
                p.equipment_id
            )

            if -delta > physical - assigned:
                return jsonify({
                    'error': (
                        'The purchase adjustment would make stock negative'
                    )
                }), 409

        old_qty = p.quantity
        p.quantity = new_qty

        if 'reference' in d:
            p.supplier_reference = d.get('reference')

        if 'remarks' in d:
            p.remarks = d.get('remarks')

        if delta:
            record_tx(
                p.base_id,
                p.equipment_id,
                'PURCHASE_ADJUSTMENT',
                delta,
                date.today(),
                'PURCHASE_ADJUSTMENT',
                p.id
            )

        audit(
            'UPDATE',
            'PURCHASE',
            p.id,
            p.base_id,
            {
                'old_quantity': old_qty,
                'new_quantity': new_qty
            }
        )

        db.session.commit()

        return jsonify(serialize_purchase(p))

    except (ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


# ==================================================
# TRANSFERS
# ==================================================

@api.get('/transfers')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def transfers_list():
    q = Transfer.query

    if current_user().role.name != ROLE_ADMIN:
        bid = current_user().base_id
        q = q.filter(
            or_(
                Transfer.source_base_id == bid,
                Transfer.destination_base_id == bid
            )
        )

    return jsonify(list_payload(q, serialize_transfer))


@api.get('/transfers/<int:transfer_id>')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def transfer_detail(transfer_id):
    t = db.session.get(Transfer, transfer_id)

    if not t:
        return jsonify({
            'error': 'Transfer not found'
        }), 404

    if current_user().role.name != ROLE_ADMIN:
        if current_user().base_id not in [
            t.source_base_id,
            t.destination_base_id
        ]:
            return jsonify({
                'error': 'Access denied'
            }), 403

    return jsonify(serialize_transfer(t))


@api.post('/transfers')
@access(ROLE_ADMIN, ROLE_COMMANDER, ROLE_LOGISTICS)
def transfer_create():
    try:
        d = request.get_json() or {}

        src = int(d['source_base_id'])
        dst = int(d['destination_base_id'])
        eid = int(d['equipment_id'])
        qty = positive_int(d.get('quantity'))
        dt = parse_date(d.get('date'), 'date')
        ref = (d.get('reference') or '').strip()

        if src == dst:
            return jsonify({
                'error': 'Source and destination bases must be different'
            }), 400

        if not allowed_base(src):
            return jsonify({
                'error': 'You cannot transfer stock from this base'
            }), 403

        if (
            not db.session.get(Base, src)
            or not db.session.get(Base, dst)
            or not db.session.get(Equipment, eid)
        ):
            return jsonify({
                'error': (
                    'Invalid source base, destination base or equipment'
                )
            }), 400

        _, _, available = stock_totals(src, eid)

        if qty > available:
            return jsonify({
                'error': f'Only {available} unassigned units are available'
            }), 409

        if not ref:
            ref = (
                f'TRF-{datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")}'
            )

        t = Transfer(
            source_base_id=src,
            destination_base_id=dst,
            equipment_id=eid,
            quantity=qty,
            transfer_date=dt,
            reference=ref,
            remarks=d.get('remarks'),
            created_by=current_user().id
        )

        db.session.add(t)
        db.session.flush()

        record_tx(
            src, eid, 'TRANSFER_OUT', -qty, dt, 'TRANSFER', t.id
        )
        record_tx(
            dst, eid, 'TRANSFER_IN', qty, dt, 'TRANSFER', t.id
        )

        audit(
            'CREATE',
            'TRANSFER',
            t.id,
            src,
            {
                'destination_base_id': dst,
                'quantity': qty,
                'equipment_id': eid
            }
        )

        db.session.commit()

        return jsonify(serialize_transfer(t)), 201

    except (KeyError, ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'Transfer reference must be unique'
        }), 409


# ==================================================
# ASSIGNMENTS
# ==================================================

@api.get('/assignments')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def assignments_list():
    q = Assignment.query

    if current_user().role.name != ROLE_ADMIN:
        q = q.filter_by(base_id=current_user().base_id)

    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'].upper())

    return jsonify(list_payload(q, serialize_assignment))


@api.post('/assignments')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def assignment_create():
    try:
        d = request.get_json() or {}

        bid = int(d['base_id'])
        eid = int(d['equipment_id'])
        qty = positive_int(d.get('quantity'))
        dt = parse_date(d.get('date'), 'date')
        pid = (d.get('personnel_id') or '').strip()
        pname = (d.get('personnel_name') or '').strip()

        if not allowed_base(bid):
            return jsonify({
                'error': 'You cannot assign assets at this base'
            }), 403

        if not pid or not pname:
            return jsonify({
                'error': 'Personnel ID and name are required'
            }), 400

        _, _, available = stock_totals(bid, eid)

        if qty > available:
            return jsonify({
                'error': f'Only {available} unassigned units are available'
            }), 409

        a = Assignment(
            base_id=bid,
            equipment_id=eid,
            quantity=qty,
            assignment_date=dt,
            personnel_id=pid,
            personnel_name=pname,
            remarks=d.get('remarks'),
            created_by=current_user().id
        )

        db.session.add(a)
        db.session.flush()

        audit(
            'CREATE',
            'ASSIGNMENT',
            a.id,
            bid,
            {
                'quantity': qty,
                'personnel_id': pid
            }
        )

        db.session.commit()

        return jsonify(serialize_assignment(a)), 201

    except (KeyError, ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


@api.put('/assignments/<int:assignment_id>')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def assignment_update(assignment_id):
    a = db.session.get(Assignment, assignment_id)

    if not a:
        return jsonify({
            'error': 'Assignment not found'
        }), 404

    if not allowed_base(a.base_id):
        return jsonify({
            'error': 'Access denied'
        }), 403

    d = request.get_json() or {}

    if d.get('status', '').upper() == 'RETURNED':
        a.status = 'RETURNED'

        a.return_date = (
            parse_date(d['return_date'], 'return_date')
            if d.get('return_date')
            else date.today()
        )

        audit(
            'RETURN',
            'ASSIGNMENT',
            a.id,
            a.base_id,
            {'quantity': a.quantity}
        )

        db.session.commit()

    return jsonify(serialize_assignment(a))


# ==================================================
# EXPENDITURES
# ==================================================

@api.get('/expenditures')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def expenditures_list():
    q = Expenditure.query

    if current_user().role.name != ROLE_ADMIN:
        q = q.filter_by(base_id=current_user().base_id)

    return jsonify(list_payload(q, serialize_expenditure))


@api.post('/expenditures')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def expenditure_create():
    try:
        d = request.get_json() or {}

        bid = int(d['base_id'])
        eid = int(d['equipment_id'])
        qty = positive_int(d.get('quantity'))
        dt = parse_date(d.get('date'), 'date')
        reason = (d.get('reason') or '').strip()

        if not allowed_base(bid):
            return jsonify({
                'error': 'You cannot record expenditure for this base'
            }), 403

        if not reason:
            return jsonify({
                'error': 'Reason is required'
            }), 400

        _, _, available = stock_totals(bid, eid)

        if qty > available:
            return jsonify({
                'error': f'Only {available} unassigned units are available'
            }), 409

        e = Expenditure(
            base_id=bid,
            equipment_id=eid,
            quantity=qty,
            expenditure_date=dt,
            reason=reason,
            reference=d.get('reference'),
            remarks=d.get('remarks'),
            created_by=current_user().id
        )

        db.session.add(e)
        db.session.flush()

        record_tx(
            bid, eid, 'EXPENDITURE', -qty, dt,
            'EXPENDITURE', e.id
        )

        audit(
            'CREATE',
            'EXPENDITURE',
            e.id,
            bid,
            {
                'quantity': qty,
                'reason': reason
            }
        )

        db.session.commit()

        return jsonify(serialize_expenditure(e)), 201

    except (KeyError, ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


# ==================================================
# INVENTORY
# ==================================================

@api.get('/inventory')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def inventory_list():
    bid = request.args.get('base_id', type=int)
    eid = request.args.get('equipment_id', type=int)

    if current_user().role.name != ROLE_ADMIN:
        bid = current_user().base_id

    rows = inventory_summary(bid, eid)

    search = (request.args.get('search') or '').lower()

    if search:
        rows = [
            r for r in rows
            if search in r['equipment'].lower()
            or search in r['base'].lower()
        ]

    return jsonify({
        'items': rows,
        'total': len(rows)
    })


# ==================================================
# USER MANAGEMENT AND APPROVAL
# ==================================================

@api.get('/users')
@access(ROLE_ADMIN)
def users_list():
    users = User.query.order_by(User.created_at.desc()).all()

    return jsonify({
        'items': [
            {
                'id': u.id,
                'name': u.name,
                'email': u.email,
                'role': u.role.name if u.role else None,
                'base_id': u.base_id,
                'base': u.base.name if u.base else None,
                'active': u.active,
                'status': u.status,
                'email_verified': u.email_verified,
                'created_at': u.created_at.isoformat()
            }
            for u in users
        ]
    })


@api.get('/users/pending')
@access(ROLE_ADMIN)
def pending_users():
    users = User.query.filter_by(
        status='PENDING'
    ).order_by(User.created_at.asc()).all()

    return jsonify({
        'items': [
            {
                'id': u.id,
                'name': u.name,
                'email': u.email,
                'email_verified': u.email_verified,
                'created_at': u.created_at.isoformat()
            }
            for u in users
        ]
    })


@api.post('/users/<int:user_id>/approve')
@access(ROLE_ADMIN)
def approve_user(user_id):
    try:
        user = db.session.get(User, user_id)

        if not user:
            return jsonify({
                'error': 'User not found'
            }), 404

        if user.status != 'PENDING':
            return jsonify({
                'error': 'Only pending users can be approved'
            }), 409

        if not user.email_verified:
            return jsonify({
                'error': 'The user must verify their email first'
            }), 400

        data = request.get_json(silent=True) or {}
        role_name = (data.get('role') or '').strip().upper()

        if role_name not in [ROLE_COMMANDER, ROLE_LOGISTICS]:
            return jsonify({
                'error': 'Choose BASE_COMMANDER or LOGISTICS_OFFICER'
            }), 400

        role = Role.query.filter_by(name=role_name).first()

        if not role:
            return jsonify({
                'error': 'Selected role does not exist'
            }), 400

        try:
            base_id = int(data.get('base_id'))
        except (TypeError, ValueError):
            return jsonify({
                'error': 'A valid military base is required'
            }), 400

        base = db.session.get(Base, base_id)

        if not base or not base.active:
            return jsonify({
                'error': 'Selected base is invalid or inactive'
            }), 400

        user.role_id = role.id
        user.base_id = base.id
        user.status = 'APPROVED'

        admin = current_user()

        db.session.add(
            AuditLog(
                user_id=admin.id,
                role=admin.role.name,
                action='APPROVE',
                module='USER',
                record_id=user.id,
                base_id=base.id,
                details={
                    'approved_email': user.email,
                    'assigned_role': role.name,
                    'assigned_base': base.name
                }
            )
        )

        db.session.commit()

        return jsonify({
            'message': 'User approved successfully',
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'role': role.name,
                'base_id': base.id,
                'base': base.name,
                'status': user.status,
                'email_verified': user.email_verified
            }
        })

    except Exception:
        db.session.rollback()
        current_app.logger.exception('User approval failed')
        return jsonify({
            'error': 'Unable to approve user'
        }), 500


@api.post('/users/<int:user_id>/reject')
@access(ROLE_ADMIN)
def reject_user(user_id):
    try:
        user = db.session.get(User, user_id)

        if not user:
            return jsonify({
                'error': 'User not found'
            }), 404

        if user.status != 'PENDING':
            return jsonify({
                'error': 'Only pending users can be rejected'
            }), 409

        admin = current_user()
        user.status = 'REJECTED'

        db.session.add(
            AuditLog(
                user_id=admin.id,
                role=admin.role.name,
                action='REJECT',
                module='USER',
                record_id=user.id,
                base_id=None,
                details={
                    'rejected_email': user.email
                }
            )
        )

        db.session.commit()

        return jsonify({
            'message': 'User registration rejected successfully'
        })

    except Exception:
        db.session.rollback()
        current_app.logger.exception('User rejection failed')
        return jsonify({
            'error': 'Unable to reject user'
        }), 500


@api.post('/users')
@access(ROLE_ADMIN)
def user_create():
    try:
        d = request.get_json() or {}

        role = Role.query.filter_by(
            name=(d.get('role') or '').strip().upper()
        ).first()

        email = (d.get('email') or '').lower().strip()
        password = d.get('password') or ''
        name = (d.get('name') or '').strip()

        if not name or not email or not role or len(password) < 10:
            return jsonify({
                'error': (
                    'Valid name, role, email and password of at least '
                    '10 characters are required'
                )
            }), 400

        if User.query.filter_by(email=email).first():
            return jsonify({
                'error': 'An account with this email already exists'
            }), 409

        base_id = d.get('base_id') or None

        if role.name != ROLE_ADMIN:
            if not base_id:
                return jsonify({
                    'error': 'A valid assigned base is required for this role'
                }), 400

            try:
                base_id = int(base_id)
            except (ValueError, TypeError):
                return jsonify({
                    'error': 'Invalid base ID'
                }), 400

            base = db.session.get(Base, base_id)

            if not base or not base.active:
                return jsonify({
                    'error': 'Invalid or inactive base'
                }), 400
        else:
            base_id = None

        u = User(
            name=name,
            email=email,
            password_hash=bcrypt.generate_password_hash(
                password
            ).decode('utf-8'),
            role_id=role.id,
            base_id=base_id,
            active=True,
            status='APPROVED',
            email_verified=True
        )

        db.session.add(u)
        db.session.flush()

        audit(
            'CREATE',
            'USER',
            u.id,
            u.base_id,
            {'email': email, 'role': role.name}
        )

        db.session.commit()

        return jsonify({
            'id': u.id,
            'name': u.name,
            'email': u.email,
            'role': role.name,
            'status': u.status
        }), 201

    except (KeyError, ValueError) as e:
        db.session.rollback()
        return jsonify({
            'error': str(e)
        }), 400

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            'error': 'Email already exists'
        }), 409

    except Exception:
        db.session.rollback()
        current_app.logger.exception('Admin user creation failed')
        return jsonify({
            'error': 'Unable to create user'
        }), 500


@api.put('/users/<int:user_id>')
@access(ROLE_ADMIN)
def user_update(user_id):
    u = db.session.get(User, user_id)

    if not u:
        return jsonify({
            'error': 'User not found'
        }), 404

    d = request.get_json(silent=True) or {}

    if 'active' in d:
        u.active = bool(d['active'])

    if d.get('base_id') is not None:
        try:
            new_base_id = (
                int(d['base_id']) if d['base_id'] else None
            )
        except (TypeError, ValueError):
            return jsonify({
                'error': 'Invalid base ID'
            }), 400

        if new_base_id is not None:
            base = db.session.get(Base, new_base_id)

            if not base or not base.active:
                return jsonify({
                    'error': 'Invalid or inactive base'
                }), 400

        u.base_id = new_base_id

    audit(
        'UPDATE',
        'USER',
        u.id,
        u.base_id,
        {
            'active': u.active,
            'base_id': u.base_id
        }
    )

    db.session.commit()

    return jsonify({
        'message': 'User updated successfully'
    })


# ==================================================
# AUDIT LOGS
# ==================================================

@api.get('/audit-logs')
@access(ROLE_ADMIN, ROLE_COMMANDER)
def audit_logs():
    q = AuditLog.query

    if current_user().role.name != ROLE_ADMIN:
        q = q.filter_by(base_id=current_user().base_id)

    page = max(1, request.args.get('page', 1, type=int))
    per_page = min(100, request.args.get('per_page', 20, type=int))

    p = q.order_by(
        AuditLog.created_at.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        'items': [
            {
                'id': x.id,
                'user': x.user.name,
                'role': x.role,
                'action': x.action,
                'module': x.module,
                'record_id': x.record_id,
                'base': x.base.name if x.base else None,
                'details': x.details,
                'timestamp': x.created_at.isoformat()
            }
            for x in p.items
        ],
        'total': p.total,
        'page': p.page,
        'pages': p.pages
    })
