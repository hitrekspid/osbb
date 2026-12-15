import sqlite3, os, random
from werkzeug.security import generate_password_hash as h

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "osbb.db")
    if os.path.exists(path):
        os.remove(path)
    c = sqlite3.connect(path)
    c.executescript(open(os.path.join(here, "schema.sql"), encoding="utf-8").read())
    c.execute("INSERT INTO buildings VALUES(1,'м. Київ, вул. Прикладна, 10','ОСББ «Затишок»')")
    random.seed(1)
    names = ["Коваленко", "Шевченко", "Бондаренко", "Ткаченко", "Мельник", "Кравчук",
             "Олійник", "Лисенко", "Поліщук", "Савченко"]
    for i in range(1, 11):
        c.execute("INSERT INTO apartments(building_id,number,area,account_no,owner) VALUES(1,?,?,?,?)",
                  (str(i), random.choice([38.5, 52.0, 64.3, 75.8]), f"ОР-{i:04d}", f"{names[i-1]} О."))
        c.execute("INSERT INTO residents(apartment_id,full_name,phone) VALUES(?,?,?)",
                  (i, f"{names[i-1]} Олег", f"+38050000{i:04d}"))
        for k, svc in enumerate(("water", "electro")):
            c.execute("INSERT INTO meters(apartment_id,service,serial,active) VALUES(?,?,?,1)",
                      (i, svc, f"{svc[:2].upper()}-{i:03d}"))
            base = 100 if svc == "water" else 1000
            mid = (i - 1) * 2 + k + 1
            c.execute("INSERT INTO readings(meter_id,period,value,source,status) VALUES(?,?,?,?,?)",
                      (mid, "2026-10", base + i, "staff", "ok"))
    for svc, rate in (("water", 42.0), ("electro", 4.32), ("heat", 38.5), ("maint", 6.0)):
        c.execute("INSERT INTO tariffs(service,rate,valid_from) VALUES(?,?,?)", (svc, rate, "2026-01-01"))
    c.execute("INSERT INTO users(login,pass_hash,role) VALUES('admin',?,'admin')", (h("admin123"),))
    c.execute("INSERT INTO users(login,pass_hash,role) VALUES('buh',?,'staff')", (h("buh123"),))
    c.execute("INSERT INTO users(login,pass_hash,role) VALUES('head',?,'head')", (h("head123"),))
    c.execute("INSERT INTO users(login,pass_hash,role,apartment_id) VALUES('res1',?,'resident',1)", (h("res123"),))
    c.commit(); c.close()

if __name__ == "__main__":
    main(); print("БД створено: osbb.db")
