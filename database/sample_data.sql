INSERT INTO roles(name) VALUES ('ADMIN'),('BASE_COMMANDER'),('LOGISTICS_OFFICER') ON CONFLICT(name) DO NOTHING;
INSERT INTO bases(name,code,location) VALUES ('North Base','NB-01','Fictional Region North'),('Central Base','CB-02','Fictional Region Central'),('South Base','SB-03','Fictional Region South') ON CONFLICT(code) DO NOTHING;
INSERT INTO equipment_categories(name) VALUES ('Vehicles'),('Communications'),('General Equipment') ON CONFLICT(name) DO NOTHING;
INSERT INTO equipment(name,code,category_id,unit) SELECT v.name,v.code,c.id,v.unit FROM (VALUES ('Utility Vehicle','VEH-001','Vehicles','vehicles'),('Transport Truck','VEH-002','Vehicles','vehicles'),('Radio Set','COM-001','Communications','sets'),('Field Kit','GEN-001','General Equipment','kits')) AS v(name,code,category,unit) JOIN equipment_categories c ON c.name=v.category ON CONFLICT(code) DO NOTHING;
-- Create demo accounts with backend/seed.py to generate secure password hashes.
