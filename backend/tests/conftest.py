import pytest
from app import create_app, db, bcrypt
from app.models import Role, Base, User, EquipmentCategory, Equipment

@pytest.fixture
def app():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','JWT_SECRET_KEY':'test-secret','BCRYPT_LOG_ROUNDS':4})
    with app.app_context():
        admin_role=Role(name='ADMIN')
        commander_role=Role(name='BASE_COMMANDER')
        logistics_role=Role(name='LOGISTICS_OFFICER')
        db.session.add_all([admin_role,commander_role,logistics_role])
        base=Base(name='Test Base',code='TB',location='Test')
        other=Base(name='Other Base',code='OB',location='Test')
        db.session.add_all([base,other])
        db.session.flush()
        category=EquipmentCategory(name='General Equipment')
        db.session.add(category)
        db.session.flush()
        equipment=Equipment(name='Test Kit',code='KIT-01',category_id=category.id,unit='kits')
        db.session.add(equipment)
        db.session.flush()
        db.session.add_all([
            User(name='Admin',email='admin@test.local',password_hash=bcrypt.generate_password_hash('Testing12345').decode('utf-8'),role=admin_role),
            User(name='Commander',email='commander@test.local',password_hash=bcrypt.generate_password_hash('Testing12345').decode('utf-8'),role=commander_role,base_id=base.id),
            User(name='Logistics',email='logistics@test.local',password_hash=bcrypt.generate_password_hash('Testing12345').decode('utf-8'),role=logistics_role,base_id=base.id),
        ])
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def token(client):
    response=client.post('/api/auth/login',json={'email':'admin@test.local','password':'Testing12345'})
    return response.json['access_token']

@pytest.fixture
def auth_headers(token):
    return {'Authorization':f'Bearer {token}'}
