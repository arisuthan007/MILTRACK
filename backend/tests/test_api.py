from datetime import date

def login(client,email='admin@test.local'):
    response=client.post('/api/auth/login',json={'email':email,'password':'Testing12345'})
    assert response.status_code==200
    return {'Authorization':f"Bearer {response.json['access_token']}"}

def test_health(client):
    response=client.get('/health')
    assert response.status_code==200
    assert response.json['status']=='ok'

def test_login_and_invalid_login(client):
    assert client.post('/api/auth/login',json={'email':'admin@test.local','password':'Testing12345'}).status_code==200
    assert client.post('/api/auth/login',json={'email':'admin@test.local','password':'wrong'}).status_code==401

def test_purchase_updates_inventory(client,auth_headers):
    response=client.post('/api/purchases',headers=auth_headers,json={'base_id':1,'equipment_id':1,'quantity':8,'date':date.today().isoformat(),'reference':'PO-TEST-1'})
    assert response.status_code==201
    inventory=client.get('/api/inventory',headers=auth_headers)
    assert inventory.status_code==200
    assert inventory.json['items'][0]['closing_balance']==8
    assert inventory.json['items'][0]['available']==8

def test_transfer_is_atomic_and_checks_available_stock(client,auth_headers):
    client.post('/api/purchases',headers=auth_headers,json={'base_id':1,'equipment_id':1,'quantity':5,'date':date.today().isoformat(),'reference':'PO-TEST-2'})
    too_much=client.post('/api/transfers',headers=auth_headers,json={'source_base_id':1,'destination_base_id':2,'equipment_id':1,'quantity':6,'date':date.today().isoformat(),'reference':'TRF-TEST-1'})
    assert too_much.status_code==409
    moved=client.post('/api/transfers',headers=auth_headers,json={'source_base_id':1,'destination_base_id':2,'equipment_id':1,'quantity':3,'date':date.today().isoformat(),'reference':'TRF-TEST-2'})
    assert moved.status_code==201
    inventory=client.get('/api/inventory',headers=auth_headers).json['items']
    balances={row['base_id']:row['closing_balance'] for row in inventory}
    assert balances[1]==2
    assert balances[2]==3

def test_logistics_role_cannot_access_user_management(client):
    headers=login(client,'logistics@test.local')
    assert client.get('/api/users',headers=headers).status_code==403
    assert client.get('/api/purchases',headers=headers).status_code==200

def test_commander_cannot_read_another_base_inventory(client):
    headers=login(client,'commander@test.local')
    rows=client.get('/api/inventory',headers=headers)
    assert rows.status_code==200
    assert all(row['base_id']==1 for row in rows.json['items'])
    denied=client.post('/api/purchases',headers=headers,json={'base_id':2,'equipment_id':1,'quantity':1,'date':date.today().isoformat()})
    assert denied.status_code==403
