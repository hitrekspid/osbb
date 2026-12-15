IF DB_ID(N'OsbbBilling') IS NULL CREATE DATABASE OsbbBilling;
GO
USE OsbbBilling;
GO
DROP VIEW  IF EXISTS dbo.v_balance;
DROP TABLE IF EXISTS dbo.audit_log, dbo.payments, dbo.charges, dbo.tariffs, dbo.readings,
                     dbo.meters, dbo.residents, dbo.users, dbo.apartments, dbo.buildings;
GO
CREATE TABLE dbo.buildings(
  id INT IDENTITY(1,1) CONSTRAINT PK_buildings PRIMARY KEY,
  address NVARCHAR(200) NOT NULL,
  name NVARCHAR(100) NULL);
CREATE TABLE dbo.apartments(
  id INT IDENTITY(1,1) CONSTRAINT PK_apartments PRIMARY KEY,
  building_id INT NOT NULL CONSTRAINT FK_apt_building REFERENCES dbo.buildings(id),
  number NVARCHAR(10) NOT NULL CONSTRAINT UQ_apt_number UNIQUE,
  area DECIMAL(8,2) NOT NULL CONSTRAINT CK_apt_area CHECK(area>0),
  account_no NVARCHAR(20) NOT NULL CONSTRAINT UQ_apt_account UNIQUE,
  owner NVARCHAR(150) NOT NULL);
CREATE TABLE dbo.users(
  id INT IDENTITY(1,1) CONSTRAINT PK_users PRIMARY KEY,
  login NVARCHAR(50) NOT NULL CONSTRAINT UQ_users_login UNIQUE,
  pass_hash NVARCHAR(300) NOT NULL,
  role NVARCHAR(20) NOT NULL CONSTRAINT CK_users_role CHECK(role IN (N'admin',N'staff',N'head',N'resident')),
  apartment_id INT NULL CONSTRAINT FK_users_apt REFERENCES dbo.apartments(id),
  active TINYINT NOT NULL CONSTRAINT DF_users_active DEFAULT 1);
CREATE TABLE dbo.residents(
  id INT IDENTITY(1,1) CONSTRAINT PK_residents PRIMARY KEY,
  apartment_id INT NOT NULL CONSTRAINT FK_res_apt REFERENCES dbo.apartments(id) ON DELETE CASCADE,
  full_name NVARCHAR(150) NOT NULL,
  phone NVARCHAR(30) NULL);
CREATE TABLE dbo.meters(
  id INT IDENTITY(1,1) CONSTRAINT PK_meters PRIMARY KEY,
  apartment_id INT NOT NULL CONSTRAINT FK_meters_apt REFERENCES dbo.apartments(id),
  service NVARCHAR(20) NOT NULL,
  serial NVARCHAR(40) NOT NULL CONSTRAINT UQ_meters_serial UNIQUE,
  active TINYINT NOT NULL CONSTRAINT DF_meters_active DEFAULT 1);
CREATE TABLE dbo.readings(
  id INT IDENTITY(1,1) CONSTRAINT PK_readings PRIMARY KEY,
  meter_id INT NOT NULL CONSTRAINT FK_read_meter REFERENCES dbo.meters(id),
  period CHAR(7) NOT NULL,
  value DECIMAL(12,3) NOT NULL CONSTRAINT CK_read_value CHECK(value>=0),
  source NVARCHAR(20) NOT NULL,
  status NVARCHAR(20) NOT NULL CONSTRAINT DF_read_status DEFAULT N'pending',
  CONSTRAINT UQ_read_meter_period UNIQUE(meter_id, period));
CREATE TABLE dbo.tariffs(
  id INT IDENTITY(1,1) CONSTRAINT PK_tariffs PRIMARY KEY,
  service NVARCHAR(20) NOT NULL,
  rate DECIMAL(10,4) NOT NULL CONSTRAINT CK_tar_rate CHECK(rate>=0),
  valid_from DATE NOT NULL);
CREATE TABLE dbo.charges(
  id INT IDENTITY(1,1) CONSTRAINT PK_charges PRIMARY KEY,
  apartment_id INT NOT NULL CONSTRAINT FK_chg_apt REFERENCES dbo.apartments(id),
  period CHAR(7) NOT NULL,
  service NVARCHAR(20) NOT NULL,
  volume DECIMAL(12,3) NOT NULL,
  rate DECIMAL(10,4) NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  recalculated TINYINT NOT NULL CONSTRAINT DF_chg_recalc DEFAULT 0);
CREATE TABLE dbo.payments(
  id INT IDENTITY(1,1) CONSTRAINT PK_payments PRIMARY KEY,
  apartment_id INT NOT NULL CONSTRAINT FK_pay_apt REFERENCES dbo.apartments(id),
  amount DECIMAL(12,2) NOT NULL CONSTRAINT CK_pay_amount CHECK(amount>0),
  paid_at DATE NOT NULL,
  method NVARCHAR(20) NOT NULL);
CREATE TABLE dbo.audit_log(
  id INT IDENTITY(1,1) CONSTRAINT PK_audit PRIMARY KEY,
  user_id INT NULL CONSTRAINT FK_audit_user REFERENCES dbo.users(id),
  action NVARCHAR(50) NOT NULL,
  details NVARCHAR(400) NULL,
  ts DATETIME2(0) NOT NULL);
GO
CREATE INDEX ix_charges_apt_period ON dbo.charges(apartment_id, period);
CREATE INDEX ix_payments_apt ON dbo.payments(apartment_id);
CREATE INDEX ix_readings_meter ON dbo.readings(meter_id, period);
GO
CREATE VIEW dbo.v_balance AS
SELECT a.id AS apartment_id, a.number,
       COALESCE((SELECT SUM(p.amount) FROM dbo.payments p WHERE p.apartment_id=a.id),0)
     - COALESCE((SELECT SUM(c.amount) FROM dbo.charges  c WHERE c.apartment_id=a.id),0) AS balance
FROM dbo.apartments a;
GO
/* ---------- демонстраційні дані ---------- */
INSERT INTO dbo.buildings(address,name) VALUES(N'м. Київ, вул. Прикладна, 10',N'ОСББ «Затишок»');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'1',52.0,N'ОР-0001',N'Коваленко О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'2',38.5,N'ОР-0002',N'Шевченко О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'3',64.3,N'ОР-0003',N'Бондаренко О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'4',38.5,N'ОР-0004',N'Ткаченко О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'5',75.8,N'ОР-0005',N'Мельник О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'6',75.8,N'ОР-0006',N'Кравчук О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'7',75.8,N'ОР-0007',N'Олійник О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'8',75.8,N'ОР-0008',N'Лисенко О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'9',52.0,N'ОР-0009',N'Поліщук О.');
INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'10',38.5,N'ОР-0010',N'Савченко О.');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(1,N'Коваленко Олег',N'+380500000001');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(2,N'Шевченко Олег',N'+380500000002');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(3,N'Бондаренко Олег',N'+380500000003');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(4,N'Ткаченко Олег',N'+380500000004');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(5,N'Мельник Олег',N'+380500000005');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(6,N'Кравчук Олег',N'+380500000006');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(7,N'Олійник Олег',N'+380500000007');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(8,N'Лисенко Олег',N'+380500000008');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(9,N'Поліщук Олег',N'+380500000009');
INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES(10,N'Савченко Олег',N'+380500000010');
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(1,N'water',N'WA-001',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(1,N'electro',N'EL-001',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(2,N'water',N'WA-002',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(2,N'electro',N'EL-002',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(3,N'water',N'WA-003',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(3,N'electro',N'EL-003',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(4,N'water',N'WA-004',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(4,N'electro',N'EL-004',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(5,N'water',N'WA-005',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(5,N'electro',N'EL-005',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(6,N'water',N'WA-006',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(6,N'electro',N'EL-006',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(7,N'water',N'WA-007',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(7,N'electro',N'EL-007',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(8,N'water',N'WA-008',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(8,N'electro',N'EL-008',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(9,N'water',N'WA-009',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(9,N'electro',N'EL-009',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(10,N'water',N'WA-010',1);
INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES(10,N'electro',N'EL-010',1);
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(1,'2026-10',101,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(2,'2026-10',1001,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(3,'2026-10',102,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(4,'2026-10',1002,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(5,'2026-10',103,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(6,'2026-10',1003,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(7,'2026-10',104,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(8,'2026-10',1004,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(9,'2026-10',105,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(10,'2026-10',1005,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(11,'2026-10',106,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(12,'2026-10',1006,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(13,'2026-10',107,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(14,'2026-10',1007,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(15,'2026-10',108,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(16,'2026-10',1008,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(17,'2026-10',109,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(18,'2026-10',1009,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(19,'2026-10',110,N'staff',N'ok');
INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES(20,'2026-10',1010,N'staff',N'ok');
INSERT INTO dbo.tariffs(service,rate,valid_from) VALUES(N'water',42.0,'2026-01-01');
INSERT INTO dbo.tariffs(service,rate,valid_from) VALUES(N'electro',4.32,'2026-01-01');
INSERT INTO dbo.tariffs(service,rate,valid_from) VALUES(N'heat',38.5,'2026-01-01');
INSERT INTO dbo.tariffs(service,rate,valid_from) VALUES(N'maint',6.0,'2026-01-01');
INSERT INTO dbo.users(login,pass_hash,role,apartment_id,active) VALUES(N'admin',N'scrypt:32768:8:1$oqaNiiRnLX1Pd1sT$93bee17d401f4e1c4a71b655d69421d68136bf90d24035b09708f53bf463ff2f0797a2bd24908a3b10b57d39867b49d4fe5ef0fd9e35daac5324761a1569a9a6',N'admin',NULL,1);
INSERT INTO dbo.users(login,pass_hash,role,apartment_id,active) VALUES(N'buh',N'scrypt:32768:8:1$Rm9MvZtL5W4kPeIi$a7b2e254f5b7ac3e369a1083512459445a8fbc9109406cca79daee52623b7ad42f2dad4d9841ff6078800c8d2e1de440d5fb9eef7ea8be0e5467db3523684b7a',N'staff',NULL,1);
INSERT INTO dbo.users(login,pass_hash,role,apartment_id,active) VALUES(N'head',N'scrypt:32768:8:1$AkWaOe6RA8sTGaiK$edb8a7e734ffc771af48ae0749f3a9508f02e2df6342a0ff7d367477f1b4b74cbd742cef97fc9a4ed789d17206b5896c5532cb208dc485a70b4c2f854771023c',N'head',NULL,1);
INSERT INTO dbo.users(login,pass_hash,role,apartment_id,active) VALUES(N'res1',N'scrypt:32768:8:1$t89iyiJZGDVC9dbL$237276872bf1fe42ba964fbf50aa1534769602b78827f9d58c051f97b459d1ffc23afa05e86c6732c47eb79229f8e8701346e9ccd246fd6d58f2f20d4e5bd7d4',N'resident',1,1);
GO
/* ---------- приклади запитів ---------- */
-- SELECT * FROM dbo.v_balance WHERE balance < 0;               -- боржники
-- SELECT service, SUM(amount) AS total FROM dbo.charges WHERE period='2026-11' GROUP BY service;
-- SELECT TOP 10 * FROM dbo.audit_log ORDER BY id DESC;         -- останні дії
