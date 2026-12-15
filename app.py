import csv, io, os
import dbx
from datetime import date, datetime
from functools import wraps
from flask import (Flask, g, request, redirect, url_for, session, flash,
                   render_template, Response, abort)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "osbb-demo-key"
ROLES = {"admin": "Адміністратор", "staff": "Працівник ОСББ / бухгалтер",
         "head": "Керівник ОСББ", "resident": "Мешканець"}
SERVICES = {"water": ("Холодна вода", "м³"), "electro": ("Електроенергія", "кВт·год"),
            "heat": ("Опалення", "м²"), "maint": ("Утримання будинку", "м²")}
METERED = ("water", "electro")  # решта - за площею


def db():
    if "db" not in g:
        g.db = dbx.Conn()
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()


def q(sql, *a):
    return db().execute(sql, a).fetchall()


def audit(action, details=""):
    db().execute("INSERT INTO audit_log(user_id,action,details,ts) VALUES(?,?,?,?)",
                 (session.get("uid"), action, details, datetime.now().isoformat(" ", "seconds")))
    db().commit()


def login_required(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session:
                return redirect(url_for("login"))
            if roles and session["role"] not in roles:
                abort(403)
            return f(*a, **k)
        return w
    return deco


def balance(apt_id):
    c = q("SELECT COALESCE(SUM(amount),0) s FROM charges WHERE apartment_id=?", apt_id)[0]["s"]
    p = q("SELECT COALESCE(SUM(amount),0) s FROM payments WHERE apartment_id=?", apt_id)[0]["s"]
    return round(p - c, 2)  # <0 = борг


# ---------- автентифікація ----------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = q("SELECT * FROM users WHERE login=? AND active=1", request.form["login"])
        if u and check_password_hash(u[0]["pass_hash"], request.form["password"]):
            session.update(uid=u[0]["id"], role=u[0]["role"], apt=u[0]["apartment_id"],
                           login=u[0]["login"])
            audit("login")
            return redirect(url_for("home"))
        flash("Невірний логін або пароль")
    return render_template("login.html")


@app.route("/logout")
def logout():
    audit("logout")
    session.clear()
    return redirect(url_for("login"))


@app.route("/home")
@login_required()
def home():
    r = session["role"]
    if r == "resident":
        return redirect(url_for("cabinet"))
    stats = dict(
        apts=q("SELECT COUNT(*) c FROM apartments")[0]["c"],
        charged=q("SELECT COALESCE(SUM(amount),0) c FROM charges")[0]["c"],
        paid=q("SELECT COALESCE(SUM(amount),0) c FROM payments")[0]["c"])
    stats["debt"] = round(stats["charged"] - stats["paid"], 2)
    return render_template("home.html", stats=stats)


# ---------- UC-01, UC-15: користувачі та аудит ----------
@app.route("/users", methods=["GET", "POST"])
@login_required("admin")
def users():
    if request.method == "POST":
        f = request.form
        try:
            db().execute("INSERT INTO users(login,pass_hash,role,apartment_id,active) VALUES(?,?,?,?,1)",
                         (f["login"], generate_password_hash(f["password"]), f["role"],
                          f.get("apartment_id") or None))
            db().commit()
            audit("user_create", f["login"])
        except dbx.INTEGRITY:
            db().rollback()
            flash("Такий логін уже існує")
    rows = q("SELECT u.*, a.number FROM users u LEFT JOIN apartments a ON a.id=u.apartment_id")
    return render_template("users.html", rows=rows, roles=ROLES,
                           apts=q("SELECT id, number FROM apartments ORDER BY number"))


@app.route("/users/<int:uid>/toggle")
@login_required("admin")
def user_toggle(uid):
    db().execute("UPDATE users SET active=1-active WHERE id=?", (uid,))
    db().commit()
    audit("user_toggle", str(uid))
    return redirect(url_for("users"))


@app.route("/audit")
@login_required("admin")
def audit_view():
    rows = q("SELECT l.*, u.login FROM audit_log l LEFT JOIN users u ON u.id=l.user_id "
             "ORDER BY l.id DESC LIMIT 200")
    return render_template("audit.html", rows=rows)


# ---------- UC-02: будинок, квартири, мешканці ----------
@app.route("/apartments", methods=["GET", "POST"])
@login_required("admin", "staff")
def apartments():
    if request.method == "POST":
        f = request.form
        try:
            db().execute("INSERT INTO apartments(building_id,number,area,account_no,owner) VALUES(1,?,?,?,?)",
                         (f["number"], float(f["area"]), "ОР-" + f["number"].zfill(4), f["owner"]))
            db().commit()
            audit("apartment_create", f["number"])
        except (dbx.INTEGRITY, ValueError):
            db().rollback()
            flash("Помилка: перевірте номер (унікальний) та площу")
    rows = q("SELECT * FROM apartments ORDER BY CAST(number AS INTEGER)")
    return render_template("apartments.html", rows=[dict(r, bal=balance(r["id"])) for r in rows])


@app.route("/apartments/<int:aid>", methods=["GET", "POST"])
@login_required("admin", "staff")
def apartment(aid):
    if request.method == "POST":
        db().execute("INSERT INTO residents(apartment_id,full_name,phone) VALUES(?,?,?)",
                     (aid, request.form["full_name"], request.form["phone"]))
        db().commit()
        audit("resident_add", f"apt={aid}")
    apt = q("SELECT * FROM apartments WHERE id=?", aid)[0]
    return render_template("apartment.html", a=apt, bal=balance(aid),
                           res=q("SELECT * FROM residents WHERE apartment_id=?", aid),
                           meters=q("SELECT * FROM meters WHERE apartment_id=?", aid))


# ---------- UC-03: лічильники ----------
@app.route("/meters", methods=["GET", "POST"])
@login_required("staff")
def meters():
    if request.method == "POST":
        f = request.form
        db().execute("INSERT INTO meters(apartment_id,service,serial,active) VALUES(?,?,?,1)",
                     (f["apartment_id"], f["service"], f["serial"]))
        db().commit()
        audit("meter_create", f["serial"])
    rows = q("SELECT m.*, a.number FROM meters m JOIN apartments a ON a.id=m.apartment_id ORDER BY a.id")
    return render_template("meters.html", rows=rows, services=SERVICES,
                           apts=q("SELECT id, number FROM apartments ORDER BY CAST(number AS INTEGER)"))


# ---------- UC-04, UC-05: показники ----------
def add_reading(meter_id, period, value, source):
    last = q("SELECT value FROM readings WHERE meter_id=? AND period<? ORDER BY period DESC LIMIT 1",
             meter_id, period)
    if q("SELECT 1 FROM readings WHERE meter_id=? AND period=?", meter_id, period):
        return "Показник за цей період уже внесено"
    if last and value < last[0]["value"]:
        return f"Показник менший за попередній ({last[0]['value']})"
    if value < 0:
        return "Показник не може бути від'ємним"
    db().execute("INSERT INTO readings(meter_id,period,value,source,status) VALUES(?,?,?,?,?)",
                 (meter_id, period, value, source, "pending" if source == "resident" else "ok"))
    db().commit()
    audit("reading_add", f"meter={meter_id} {period}={value}")
    return None


@app.route("/readings", methods=["GET", "POST"])
@login_required("staff")
def readings():
    if request.method == "POST":
        err = add_reading(int(request.form["meter_id"]), request.form["period"],
                          float(request.form["value"]), "staff")
        flash(err or "Показник збережено")
    rows = q("SELECT r.*, m.serial, m.service, a.number FROM readings r JOIN meters m ON m.id=r.meter_id "
             "JOIN apartments a ON a.id=m.apartment_id ORDER BY r.period DESC, a.id LIMIT 200")
    ms = q("SELECT m.id, m.serial, a.number FROM meters m JOIN apartments a ON a.id=m.apartment_id")
    return render_template("readings.html", rows=rows, meters=ms, services=SERVICES,
                           period=date.today().strftime("%Y-%m"))


@app.route("/readings/<int:rid>/<action>")
@login_required("staff")
def reading_check(rid, action):
    db().execute("UPDATE readings SET status=? WHERE id=?", ("ok" if action == "ok" else "rejected", rid))
    db().commit()
    audit("reading_" + action, str(rid))
    return redirect(url_for("readings"))


# ---------- UC-06: тарифи ----------
@app.route("/tariffs", methods=["GET", "POST"])
@login_required("staff")
def tariffs():
    if request.method == "POST":
        f = request.form
        db().execute("INSERT INTO tariffs(service,rate,valid_from) VALUES(?,?,?)",
                     (f["service"], float(f["rate"]), f["valid_from"]))
        db().commit()
        audit("tariff_add", f"{f['service']}={f['rate']} from {f['valid_from']}")
    return render_template("tariffs.html", rows=q("SELECT * FROM tariffs ORDER BY service, valid_from DESC"),
                           services=SERVICES)


def tariff_for(service, period):
    r = q("SELECT rate FROM tariffs WHERE service=? AND valid_from<=? ORDER BY valid_from DESC LIMIT 1",
          service, period + "-28")
    return r[0]["rate"] if r else None


# ---------- UC-07, UC-08: нарахування та перерахунок ----------
def calculate(period, apt_id=None, recalc=False):
    """Повертає кількість створених нарахувань."""
    apts = q("SELECT * FROM apartments" + (" WHERE id=?" if apt_id else ""), *([apt_id] if apt_id else []))
    n = 0
    for a in apts:
        if recalc:
            db().execute("DELETE FROM charges WHERE apartment_id=? AND period=?", (a["id"], period))
        elif q("SELECT 1 FROM charges WHERE apartment_id=? AND period=?", a["id"], period):
            continue
        for svc in SERVICES:
            rate = tariff_for(svc, period)
            if rate is None:
                continue
            if svc in METERED:
                vol = 0.0
                for m in q("SELECT id FROM meters WHERE apartment_id=? AND service=? AND active=1", a["id"], svc):
                    cur = q("SELECT value FROM readings WHERE meter_id=? AND period=? AND status='ok'", m["id"], period)
                    prev = q("SELECT value FROM readings WHERE meter_id=? AND period<? AND status='ok' "
                             "ORDER BY period DESC LIMIT 1", m["id"], period)
                    if cur and prev:
                        vol += cur[0]["value"] - prev[0]["value"]
                if vol <= 0:
                    continue
            else:
                vol = a["area"]
            db().execute("INSERT INTO charges(apartment_id,period,service,volume,rate,amount,recalculated) "
                         "VALUES(?,?,?,?,?,?,?)",
                         (a["id"], period, svc, round(vol, 3), rate, round(vol * rate, 2), int(recalc)))
            n += 1
    db().commit()
    return n


@app.route("/charges", methods=["GET", "POST"])
@login_required("staff")
def charges():
    period = request.values.get("period", date.today().strftime("%Y-%m"))
    if request.method == "POST":
        n = calculate(period, recalc=request.form.get("recalc") == "1")
        audit("charges_recalc" if request.form.get("recalc") else "charges_calc", f"{period}: {n}")
        flash(f"Створено нарахувань: {n}")
    rows = q("SELECT c.*, a.number FROM charges c JOIN apartments a ON a.id=c.apartment_id "
             "WHERE period=? ORDER BY CAST(a.number AS INTEGER), c.service", period)
    return render_template("charges.html", rows=rows, period=period, services=SERVICES,
                           total=round(sum(r["amount"] for r in rows), 2))


# ---------- UC-09: платежі ----------
@app.route("/payments", methods=["GET", "POST"])
@login_required("staff")
def payments():
    if request.method == "POST":
        f = request.form
        try:
            amt = float(f["amount"])
            if amt <= 0:
                raise ValueError
            db().execute("INSERT INTO payments(apartment_id,amount,paid_at,method) VALUES(?,?,?,?)",
                         (f["apartment_id"], amt, f["paid_at"], f["method"]))
            db().commit()
            audit("payment_add", f"apt={f['apartment_id']} {amt}")
            flash("Платіж зареєстровано")
        except ValueError:
            flash("Сума платежу має бути додатною")
    rows = q("SELECT p.*, a.number FROM payments p JOIN apartments a ON a.id=p.apartment_id "
             "ORDER BY p.paid_at DESC, p.id DESC LIMIT 100")
    return render_template("payments.html", rows=rows, today=date.today().isoformat(),
                           apts=q("SELECT id, number FROM apartments ORDER BY CAST(number AS INTEGER)"))


# ---------- UC-10, UC-13: баланс, звіти ----------
@app.route("/debts")
@login_required("staff", "head")
def debts():
    rows = [dict(a, bal=balance(a["id"])) for a in q("SELECT * FROM apartments")]
    rows = sorted([r for r in rows if r["bal"] < 0], key=lambda r: r["bal"])
    return render_template("debts.html", rows=rows, total=round(-sum(r["bal"] for r in rows), 2))


def report_data(kind, period):
    if kind == "charges":
        return (["Квартира", "Послуга", "Обсяг", "Тариф", "Сума"],
                [[r["number"], SERVICES[r["service"]][0], r["volume"], r["rate"], r["amount"]] for r in
                 q("SELECT c.*, a.number FROM charges c JOIN apartments a ON a.id=c.apartment_id "
                   "WHERE period=? ORDER BY CAST(a.number AS INTEGER)", period)])
    if kind == "payments":
        return (["Квартира", "Дата", "Сума", "Спосіб"],
                [[r["number"], r["paid_at"], r["amount"], r["method"]] for r in
                 q("SELECT p.*, a.number FROM payments p JOIN apartments a ON a.id=p.apartment_id "
                   "WHERE substr(paid_at,1,7)=? ORDER BY paid_at", period)])
    rows = [dict(a, bal=balance(a["id"])) for a in q("SELECT * FROM apartments")]
    return (["Квартира", "Особовий рахунок", "Власник", "Борг, грн"],
            [[r["number"], r["account_no"], r["owner"], -r["bal"]] for r in rows if r["bal"] < 0])


@app.route("/reports")
@login_required("staff", "head")
def reports():
    kind = request.args.get("kind", "debts")
    period = request.args.get("period", date.today().strftime("%Y-%m"))
    head, rows = report_data(kind, period)
    if request.args.get("export") == "csv":
        s = io.StringIO()
        w = csv.writer(s, delimiter=";")
        w.writerow(head)
        w.writerows(rows)
        audit("report_export", f"{kind} {period}")
        return Response("\ufeff" + s.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={kind}_{period}.csv"})
    return render_template("reports.html", head=head, rows=rows, kind=kind, period=period)


# ---------- UC-11, UC-12, UC-14: кабінет мешканця ----------
@app.route("/cabinet", methods=["GET", "POST"])
@login_required("resident")
def cabinet():
    aid = session["apt"]
    if request.method == "POST":
        err = add_reading(int(request.form["meter_id"]), request.form["period"],
                          float(request.form["value"]), "resident")
        flash(err or "Показник надіслано на перевірку")
    apt = q("SELECT * FROM apartments WHERE id=?", aid)[0]
    return render_template(
        "cabinet.html", a=apt, bal=balance(aid), services=SERVICES, period=date.today().strftime("%Y-%m"),
        meters=q("SELECT * FROM meters WHERE apartment_id=? AND active=1", aid),
        charges=q("SELECT * FROM charges WHERE apartment_id=? ORDER BY period DESC, service", aid),
        pays=q("SELECT * FROM payments WHERE apartment_id=? ORDER BY paid_at DESC", aid))


@app.route("/invoice/<int:aid>/<period>")
@login_required("staff", "resident")
def invoice(aid, period):
    if session["role"] == "resident" and session["apt"] != aid:
        abort(403)
    apt = q("SELECT * FROM apartments WHERE id=?", aid)[0]
    rows = q("SELECT * FROM charges WHERE apartment_id=? AND period=?", aid, period)
    return render_template("invoice.html", a=apt, rows=rows, period=period, services=SERVICES,
                           total=round(sum(r["amount"] for r in rows), 2), bal=balance(aid))


# ---------- видалення записів ----------
DELETABLE = {"users": ("admin",), "apartments": ("admin", "staff"), "residents": ("admin", "staff"),
             "meters": ("staff",), "readings": ("staff",), "tariffs": ("staff",),
             "payments": ("staff",), "charges": ("staff",)}


@app.route("/delete/<table>/<int:rid>", methods=["POST"])
@login_required()
def delete(table, rid):
    if table not in DELETABLE or session["role"] not in DELETABLE[table]:
        abort(403)
    msg = "Запис видалено"
    if table == "users" and rid == session["uid"]:
        msg = "Не можна видалити власний обліковий запис"
    elif table == "apartments" and q(
            "SELECT (SELECT COUNT(*) FROM meters WHERE apartment_id=?) + (SELECT COUNT(*) FROM charges WHERE apartment_id=?)"
            " + (SELECT COUNT(*) FROM payments WHERE apartment_id=?) + (SELECT COUNT(*) FROM users WHERE apartment_id=?) c",
            rid, rid, rid, rid)[0]["c"]:
        msg = "Не можна видалити квартиру, що має лічильники, нарахування, платежі або користувачів"
    elif table == "meters" and q("SELECT COUNT(*) c FROM readings WHERE meter_id=?", rid)[0]["c"]:
        msg = "Не можна видалити лічильник, для якого є показники (спершу видаліть показники)"
    else:
        try:
            if table == "users":
                db().execute("UPDATE audit_log SET user_id=NULL WHERE user_id=?", (rid,))
            if table == "apartments":
                db().execute("DELETE FROM residents WHERE apartment_id=?", (rid,))
            db().execute(f"DELETE FROM {table} WHERE id=?", (rid,))
            db().commit()
            audit("delete", f"{table} #{rid}")
        except dbx.INTEGRITY:
            db().rollback()
            msg = "Не можна видалити: запис пов’язаний з іншими даними"
    flash(msg)
    return redirect(request.referrer or url_for("home"))


if __name__ == "__main__":
    if not dbx.MSSQL and not os.path.exists(dbx.SQLITE_PATH):
        import init_db
        init_db.main()
    app.run(debug=True)
