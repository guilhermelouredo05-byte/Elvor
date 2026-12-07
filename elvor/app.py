"""Elvor — site + sistema de orçamentos (Flask + SQLite)."""
import csv, io, os, secrets, sqlite3, time
from datetime import datetime
from urllib.parse import quote
from flask import (Flask, Response, jsonify, redirect, render_template,
                   request, session, url_for)

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join("/tmp" if os.environ.get("VERCEL") else BASE, "elvor.db")  # na Vercel só /tmp é gravável (temporário)
WHATSAPP = os.environ.get("WHATSAPP", "556291598606")   # DDI+DDD+número, só dígitos
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Guizin.8002")    # vazio = painel desativado

app = Flask(__name__)
app.secret_key = os.environ.get("c16e31558957dc37215a98721507165db22272d3c63d7015da57cc732385503e") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  MAX_CONTENT_LENGTH=64 * 1024)

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    try:
        _init_db()
    except Exception:
        pass   # nunca derrubar o site por causa do banco

def _init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS leads(
            id INTEGER PRIMARY KEY AUTOINCREMENT, criado_em TEXT, nome TEXT,
            whatsapp TEXT, email TEXT, empresa TEXT, tipo TEXT,
            funcionalidades TEXT, prazo TEXT, faixa TEXT, descricao TEXT)""")

_hits = {}
def limited(ip, limit=5, window=600):
    now = time.time()
    _hits[ip] = [t for t in _hits.get(ip, []) if now - t < window]
    if len(_hits[ip]) >= limit:
        return True
    _hits[ip].append(now)
    return False

@app.route("/")
def home():
    return render_template("index.html", wa=WHATSAPP)

@app.route("/orcamento")
def orcamento():
    return render_template("orcamento.html")

@app.post("/api/orcamento")
def api_orcamento():
    d = request.get_json(silent=True) or {}
    if d.get("site"):                                    # honeypot
        return jsonify(ok=True, whatsapp=f"https://wa.me/{WHATSAPP}")
    if limited(request.remote_addr or "?"):
        return jsonify(ok=False, erro="Muitas tentativas. Aguarde alguns minutos."), 429
    c = lambda k, n: str(d.get(k, "")).strip()[:n]
    nome, zap, email = c("nome", 80), "".join(ch for ch in c("whatsapp", 30) if ch.isdigit()), c("email", 120)
    empresa, tipo, prazo, faixa = c("empresa", 80), c("tipo", 60), c("prazo", 60), c("faixa", 60)
    desc = c("descricao", 2000)
    funcs = ", ".join(str(x).strip()[:40] for x in (d.get("funcionalidades") or [])[:15])
    if len(nome) < 2 or not 10 <= len(zap) <= 13 or not desc:
        return jsonify(ok=False, erro="Preencha nome, WhatsApp válido e a descrição."), 400
    try:
        with db() as con:
            con.execute("""INSERT INTO leads(criado_em,nome,whatsapp,email,empresa,tipo,
                funcionalidades,prazo,faixa,descricao) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (datetime.now().strftime("%Y-%m-%d %H:%M"), nome, zap, email, empresa,
                 tipo, funcs, prazo, faixa, desc))
    except Exception:
        pass   # se o banco falhar, o pedido ainda segue para o WhatsApp
    msg = "\n".join(["*Novo pedido de site — Elvor*", f"Nome: {nome}", f"WhatsApp: {zap}",
        f"E-mail: {email or '-'}", f"Empresa: {empresa or '-'}", f"Tipo de site: {tipo or '-'}",
        f"Funcionalidades: {funcs or '-'}", f"Prazo: {prazo or '-'}", f"Investimento: {faixa or '-'}",
        "", f"Descrição: {desc}"])
    return jsonify(ok=True, whatsapp=f"https://wa.me/{WHATSAPP}?text={quote(msg)}")

@app.route("/admin", methods=["GET", "POST"])
def admin():
    erro = ""
    if not ADMIN_PASSWORD:
        return render_template("admin.html", off=True)
    if request.method == "POST" and "senha" in request.form:
        if secrets.compare_digest(request.form["senha"], ADMIN_PASSWORD):
            session["admin"] = True
            return redirect(url_for("admin"))
        erro = "Senha incorreta."
    if not session.get("admin"):
        return render_template("admin.html", login=True, erro=erro)
    try:
        with db() as con:
            leads = con.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    except Exception:
        leads = []
    return render_template("admin.html", leads=leads)

@app.post("/admin/sair")
def admin_sair():
    session.clear()
    return redirect(url_for("admin"))

@app.route("/admin/exportar.csv")
def admin_csv():
    if not session.get("admin"):
        return redirect(url_for("admin"))
    with db() as con:
        rows = con.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    if rows:
        w.writerow(rows[0].keys())
    for r in rows:   # evita injeção de fórmulas no Excel
        w.writerow([("'" + str(v)) if str(v)[:1] in "=+-@" else v for v in tuple(r)])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=orcamentos-elvor.csv"})

@app.get("/health")
def health():
    return {"status": "ok"}

init_db()
if __name__ == "__main__":
    app.run(debug=os.environ.get("DEBUG") == "1", port=int(os.environ.get("PORT", 5000)))
