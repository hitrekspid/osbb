import os, init_db, app as A
init_db.main()
c = A.app.test_client()
def login(u, p): return c.post("/login", data=dict(login=u, password=p), follow_redirects=True)
def q_count(t):
    with A.app.app_context(): return A.q(f'SELECT COUNT(*) c FROM {t}')[0]['c']
def ok(r, s=200): assert r.status_code == s, (r.status_code, r.data[:200])
login("buh", "buh123")
# нове показання листопада для всіх лічильників
for m in range(1, 21):
    r = c.post("/readings", data=dict(meter_id=m, period="2026-11", value=(110 if m % 2 else 1100) + m)); ok(r)
r = c.post("/readings", data=dict(meter_id=1, period="2026-12", value=1)); assert "менший".encode() in r.data
r = c.post("/charges", data=dict(period="2026-11", recalc="0"), follow_redirects=True); ok(r)
assert "Створено нарахувань: 40".encode() in r.data, r.data.decode()[-800:]
r = c.post("/payments", data=dict(apartment_id=1, amount=300, paid_at="2026-11-20", method="картка"), follow_redirects=True); ok(r)
ok(c.get("/debts")); ok(c.get("/reports?kind=charges&period=2026-11"))
r = c.get("/reports?kind=debts&export=csv"); ok(r); assert r.data.startswith("\ufeff".encode())
ok(c.get("/tariffs")); ok(c.get("/meters")); ok(c.get("/apartments")); ok(c.get("/apartments/1"))
ok(c.get("/users"), 403)
c.get("/logout"); login("admin", "admin123"); ok(c.get("/users")); ok(c.get("/audit")); ok(c.get("/payments"), 403)
c.get("/logout"); login("res1", "res123")
r = c.post("/cabinet", data=dict(meter_id=1, period="2026-12", value=120), follow_redirects=True); ok(r)
ok(c.get("/invoice/1/2026-11")); ok(c.get("/invoice/2/2026-11"), 403); ok(c.get("/debts"), 403)
c.get("/logout"); login("head", "head123"); ok(c.get("/reports")); ok(c.get("/home")); ok(c.get("/charges"), 403)
c.get("/logout"); login("buh", "buh123")
r = c.post("/delete/payments/1", follow_redirects=True); ok(r)
assert q_count("payments") == 0
r = c.post("/delete/meters/1", follow_redirects=True); assert "показники".encode() in r.data
r = c.post("/delete/apartments/1", follow_redirects=True); assert "Не можна".encode() in r.data
ok(c.post("/delete/users/1"), 403)
c.get("/logout"); login("res1", "res123"); ok(c.post("/delete/payments/1"), 403)
c.get("/logout"); login("admin", "admin123")
r = c.post("/delete/users/1", follow_redirects=True); assert "власний".encode() in r.data
print("ВСІ ТЕСТИ ПРОЙДЕНО")
