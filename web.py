from flask import Flask, request, redirect, session, Response
import sqlite3, csv, io
app = Flask(__name__)
app.secret_key = "danso123"
PASSWORD = "1234"

def get_db():
    conn = sqlite3.connect("smartbase.db")
    conn.execute("CREATE TABLE IF NOT EXISTS people (id INTEGER PRIMARY KEY, name TEXT, phone TEXT, mode TEXT, role TEXT, photo TEXT, notes TEXT, birthday TEXT)")
    # add new columns if old db
    try: conn.execute("ALTER TABLE people ADD COLUMN photo TEXT")
    except: pass
    try: conn.execute("ALTER TABLE people ADD COLUMN notes TEXT")
    except: pass
    try: conn.execute("ALTER TABLE people ADD COLUMN birthday TEXT")
    except: pass
    conn.commit()
    return conn

def wa_link(phone):
    p = str(phone).strip().replace(" ","").replace("+","")
    if p.startswith("0"):
        p = "233" + p[1:]
    return f"https://wa.me/{p}"

STYLE = """
<style>
body{font-family:Arial;background:#121212;color:white;padding:20px}
.card{background:#1e1e1e;padding:15px;border-radius:14px;margin-bottom:12px;border:1px solid #333}
.aim{background:#1877f2;color:white;padding:15px;border-radius:12px;margin-bottom:15px}
h1{color:#4da3ff;margin-bottom:5px}
input,button{padding:11px;margin:5px 0;width:95%;border-radius:8px;border:1px solid #444;font-size:16px;background:#2a2a2a;color:white}
button{background:#1877f2;color:white;border:none}
a.btn{color:white;padding:8px 12px;border-radius:8px;text-decoration:none;margin-right:5px;display:inline-block}
a.call{background:#007AFF}
a.wa{background:#25D366}
a.filter{background:#5856D6}
a.edit{background:#ff9500}
a.del{background:#ff3b30}
a.exp{background:#00c853}
img.p{width:60px;height:60px;border-radius:50%;object-fit:cover}
.top{display:flex;justify-content:space-between;align-items:center}
</style>
"""

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        if request.form["password"]==PASSWORD:
            session["login"]=True
            return redirect("/")
        return STYLE+"<h1>Wrong Password!</h1><a href='/login' style='color:white'>Try Again</a>"
    return STYLE+"<h1>🔒 SMARTBASE LOGIN</h1><p>Password is <b>1234</b></p><form method='POST'><input name='password' type='password' placeholder='Enter Password'><button>Login</button></form>"

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def home():
    if not session.get("login"):
        return redirect("/login")
    q = request.args.get("q","")
    role_filter = request.args.get("role","")
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT DISTINCT role FROM people WHERE role != ''")
    all_roles = [r[0] for r in cur.fetchall()]
    if q:
        cur.execute("SELECT * FROM people WHERE name LIKE ? OR phone LIKE ?", (f"%{q}%", f"%{q}%"))
    elif role_filter:
        cur.execute("SELECT * FROM people WHERE role=?", (role_filter,))
    else:
        cur.execute("SELECT * FROM people")
    rows = cur.fetchall(); conn.close()
    html = STYLE + "<div class='top'><h1>📱 SMARTBASE PRO</h1><a class='btn del' href='/logout'>Logout</a></div>"
    html += "<div class='aim'><b>🎯 Our Aim:</b><br>One App, All People.<br>Never lose any person / customer again.</div>"
    html += f"<p>Total People: <b>{len(rows)}</b> | <a class='btn exp' href='/export'>📤 Export / Backup CSV</a></p>"
    html += "<form><input name='q' placeholder='🔍 Search name or phone...' value='"+q+"'><button>Search</button></form>"
    html += "<br><b>Filter by Role:</b><br><a class='btn filter' href='/'>All</a> "
    for r in all_roles:
        html += f"<a class='btn filter' href='/?role={r}'>{r}</a> "
    html += "<br><br><a class='btn' style='background:#1877f2' href='/add'>+ Add Person</a><hr>"
    if not rows:
        html += "<p>No people found.</p>"
    for r in rows:
        # r: 0 id,1 name,2 phone,3 mode,4 role,5 photo,6 notes,7 birthday
        wa = wa_link(r[2])
        photo = r[5] if len(r)>5 and r[5] else "https://via.placeholder.com/60"
        notes = r[6] if len(r)>6 and r[6] else ""
        bday = r[7] if len(r)>7 and r[7] else ""
        html += f"<div class='card'><img class='p' src='{photo}'><br><b>{r[1]}</b><br>📞 {r[2]}<br>💬 {r[3]} - 👔 {r[4]}<br>🎂 Birthday: {bday}<br>📝 Note: {notes}<br><br><a class='btn call' href='tel:{r[2]}'>📞 Call</a> <a class='btn wa' href='{wa}' target='_blank'>💬 WhatsApp</a> <a class='btn edit' href='/edit/{r[0]}'>Edit</a> <a class='btn del' href='/delete/{r[0]}'>Delete</a></div>"
    return html

@app.route("/export")
def export():
    if not session.get("login"):
        return redirect("/login")
    conn=get_db(); cur=conn.cursor(); cur.execute("SELECT * FROM people"); rows=cur.fetchall(); conn.close()
    out=io.StringIO(); w=csv.writer(out); w.writerow(["Name","Phone","Mode","Role","Photo","Notes","Birthday"])
    for r in rows: w.writerow(r[1:])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment;filename=smartbase_backup.csv"})

@app.route("/add", methods=["GET","POST"])
def add():
    if not session.get("login"): return redirect("/login")
    if request.method=="POST":
        conn=get_db(); cur=conn.cursor()
        cur.execute("INSERT INTO people (name,phone,mode,role,photo,notes,birthday) VALUES (?,?,?,?,?,?,?)",(request.form["name"],request.form["phone"],request.form["mode"],request.form["role"],request.form["photo"],request.form["notes"],request.form["birthday"]))
        conn.commit(); conn.close(); return redirect("/")
    return STYLE+"<h1>Add Person PRO</h1><form method='POST'>Name:<input name='name' required><br>Phone:<input name='phone'><br>Mode:<input name='mode' placeholder='WhatsApp'><br>Role:<input name='role'><br>Photo Link:<input name='photo' placeholder='Paste photo link or leave empty'><br>Notes:<input name='notes' placeholder='e.g He owe me GHc100'><br>Birthday:<input name='birthday' type='date'><br><button>Add</button></form><br><a href='/' style='color:white'>Back</a>"

@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):
    if not session.get("login"): return redirect("/login")
    conn=get_db(); cur=conn.cursor()
    if request.method=="POST":
        cur.execute("UPDATE people SET name=?,phone=?,mode=?,role=?,photo=?,notes=?,birthday=? WHERE id=?",(request.form["name"],request.form["phone"],request.form["mode"],request.form["role"],request.form["photo"],request.form["notes"],request.form["birthday"],id))
        conn.commit(); conn.close(); return redirect("/")
    cur.execute("SELECT * FROM people WHERE id=?",(id,)); r=cur.fetchone(); conn.close()
    photo=r[5] if len(r)>5 and r[5] else ""; notes=r[6] if len(r)>6 and r[6] else ""; bday=r[7] if len(r)>7 and r[7] else ""
    return STYLE+f"<h1>Edit Person</h1><form method='POST'>Name:<input name='name' value='{r[1]}'><br>Phone:<input name='phone' value='{r[2]}'><br>Mode:<input name='mode' value='{r[3]}'><br>Role:<input name='role' value='{r[4]}'><br>Photo Link:<input name='photo' value='{photo}'><br>Notes:<input name='notes' value='{notes}'><br>Birthday:<input name='birthday' type='date' value='{bday}'><br><button>Save</button></form><br><a href='/' style='color:white'>Back</a>"

@app.route("/delete/<int:id>")
def delete(id):
    if not session.get("login"): return redirect("/login")
    conn=get_db(); cur=conn.cursor(); cur.execute("DELETE FROM people WHERE id=?",(id,)); conn.commit(); conn.close(); return redirect("/")

app.run(host="0.0.0.0", port=5000)
