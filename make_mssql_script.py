import random
from werkzeug.security import generate_password_hash as h
random.seed(1)
names=["Коваленко","Шевченко","Бондаренко","Ткаченко","Мельник","Кравчук","Олійник","Лисенко","Поліщук","Савченко"]
o=[]
o.append("""/* ІС обліку та білінгу комунальних послуг для ОСББ — Microsoft SQL Server (T-SQL)
   Запуск у SSMS: File > Open > File, виберіть цей файл, натисніть Execute (F5).
   Скрипт створює базу OsbbBilling, таблиці, індекси, представлення та демонстраційні дані.
   УВАГА: повторний запуск видаляє й створює таблиці заново. */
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
INSERT INTO dbo.buildings(address,name) VALUES(N'м. Київ, вул. Прикладна, 10',N'ОСББ «Затишок»');""")
areas=[random.choice([38.5,52.0,64.3,75.8]) for _ in range(10)]
for i in range(1,11):
    o.append(f"INSERT INTO dbo.apartments(building_id,number,area,account_no,owner) VALUES(1,N'{i}',{areas[i-1]},N'ОР-{i:04d}',N'{names[i-1]} О.');")
for i in range(1,11):
    o.append(f"INSERT INTO dbo.residents(apartment_id,full_name,phone) VALUES({i},N'{names[i-1]} Олег',N'+38050000{i:04d}');")
for i in range(1,11):
    o.append(f"INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES({i},N'water',N'WA-{i:03d}',1);")
    o.append(f"INSERT INTO dbo.meters(apartment_id,service,serial,active) VALUES({i},N'electro',N'EL-{i:03d}',1);")
for i in range(1,11):
    o.append(f"INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES({2*i-1},'2026-10',{100+i},N'staff',N'ok');")
    o.append(f"INSERT INTO dbo.readings(meter_id,period,value,source,status) VALUES({2*i},'2026-10',{1000+i},N'staff',N'ok');")
for s,r in (("water",42.0),("electro",4.32),("heat",38.5),("maint",6.0)):
    o.append(f"INSERT INTO dbo.tariffs(service,rate,valid_from) VALUES(N'{s}',{r},'2026-01-01');")
for lg,pw,role,apt in (("admin","admin123","admin","NULL"),("buh","buh123","staff","NULL"),("head","head123","head","NULL"),("res1","res123","resident","1")):
    o.append(f"INSERT INTO dbo.users(login,pass_hash,role,apartment_id,active) VALUES(N'{lg}',N'{h(pw)}',N'{role}',{apt},1);")
o.append("""GO
/* ---------- приклади запитів ---------- */
-- SELECT * FROM dbo.v_balance WHERE balance < 0;               -- боржники
-- SELECT service, SUM(amount) AS total FROM dbo.charges WHERE period='2026-11' GROUP BY service;
-- SELECT TOP 10 * FROM dbo.audit_log ORDER BY id DESC;         -- останні дії
""")
open('osbb_mssql.sql','w',encoding='utf-8-sig').write('\n'.join(o))
print(len(o))
