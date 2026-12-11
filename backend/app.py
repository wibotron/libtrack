"""LibTrack - Backend REST API (Flask). Data disimpan di memori (data.py)."""
import socket
from datetime import date, timedelta
from flask import Flask, jsonify, request, g
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash
import data
from config import Config

Config.validate()  # gagal cepat bila konfigurasi tidak lengkap
data.seed_admin()

app = Flask(__name__)
# Token ditandatangani (stateless) -> valid di semua instance di belakang load balancer
signer = URLSafeTimedSerializer(Config.SECRET_KEY)
LOAN_DAYS, FINE_PER_DAY = Config.LOAN_DAYS, Config.FINE_PER_DAY
TOKEN_MAX_AGE = Config.TOKEN_MAX_AGE_HOURS * 3600


def err(msg, code=400):
    return jsonify({"error": msg}), code

def find(lst, id_):
    return next((x for x in lst if x["id"] == id_), None)

def next_id(lst):
    return max((x["id"] for x in lst), default=0) + 1

def days_late(loan):
    end = date.fromisoformat(loan["return_date"]) if loan["return_date"] else date.today()
    return max((end - date.fromisoformat(loan["due_date"])).days, 0)

def view(loan):
    b, m = find(data.books, loan["book_id"]), find(data.members, loan["member_id"])
    late = days_late(loan)
    out = dict(loan, book_title=b["title"] if b else "?", member_name=m["name"] if m else "?", days_late=late)
    if loan["status"] == "borrowed":
        out["fine"] = late * FINE_PER_DAY
        out["overdue"] = late > 0
    else:
        out["overdue"] = False
    return out

def need(body, fields):
    miss = [f for f in fields if body.get(f) in (None, "")]
    return f"Field wajib: {', '.join(miss)}" if miss else None


@app.after_request
def cors(resp):
    origin = request.headers.get("Origin", "")
    if "*" in Config.CORS_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = "*"
    elif origin in Config.CORS_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Vary"] = "Origin"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp

PUBLIC = {"health", "login", "register"}

@app.before_request
def guard():
    if request.method == "OPTIONS" or request.endpoint in PUBLIC or request.endpoint is None:
        return None
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    try:
        g.user = signer.loads(token, max_age=TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return err("Belum login atau sesi berakhir", 401)
    if request.method in ("POST", "PUT", "DELETE") and g.user["role"] != "Petugas":
        return err("Hanya Petugas yang boleh mengubah data", 403)


@app.route("/health")
def health():
    return jsonify(status="ok", instance=socket.gethostname())


# ---------- auth ----------
@app.post("/api/auth/register")
def register():
    b = request.get_json(silent=True) or {}
    if (m := need(b, ["name", "email", "password"])):
        return err(m)
    if len(b["password"]) < 6:
        return err("Password minimal 6 karakter")
    if any(u["email"].lower() == b["email"].lower() for u in data.users):
        return err("Email sudah terdaftar", 409)
    role = b.get("role", "Anggota")
    if role not in ("Anggota", "Petugas"):
        return err("Peran tidak valid")
    u = {"id": next_id(data.users), "name": b["name"], "email": b["email"],
         "password": generate_password_hash(b["password"]), "role": role}
    data.users.append(u)
    return jsonify({k: u[k] for k in ("id", "name", "email", "role")}), 201

@app.post("/api/auth/login")
def login():
    b = request.get_json(silent=True) or {}
    u = next((x for x in data.users if x["email"].lower() == str(b.get("email", "")).lower()), None)
    if not u or not check_password_hash(u["password"], b.get("password", "")):
        return err("Email atau password salah", 401)
    user = {k: u[k] for k in ("id", "name", "email", "role")}
    return jsonify(token=signer.dumps(user), user=user)

@app.get("/api/auth/me")
def me():
    return jsonify(g.user)


# ---------- dashboard ----------
@app.get("/api/dashboard")
def dashboard():
    active = [l for l in data.loans if l["status"] == "borrowed"]
    recent = sorted(data.loans, key=lambda l: l["id"], reverse=True)[:5]
    return jsonify(total_books=len(data.books), total_members=len(data.members),
                   borrowed=len(active), overdue=sum(1 for l in active if days_late(l) > 0),
                   recent_loans=[view(l) for l in recent])


# ---------- books ----------
@app.get("/api/books")
def books_list():
    q = request.args.get("q", "").strip().lower()
    return jsonify([b for b in data.books if not q or q in (b["title"] + b["author"] + b["category"]).lower()])

@app.post("/api/books")
def books_create():
    b = request.get_json(silent=True) or {}
    if (m := need(b, ["title", "author", "category", "year", "stock"])):
        return err(m)
    try:
        book = {"id": next_id(data.books), "title": b["title"], "author": b["author"],
                "category": b["category"], "year": int(b["year"]), "stock": int(b["stock"])}
    except ValueError:
        return err("year dan stock harus angka")
    if book["stock"] < 0:
        return err("stock tidak boleh negatif")
    data.books.append(book)
    return jsonify(book), 201

@app.get("/api/books/<int:id>")
def books_get(id):
    return jsonify(find(data.books, id)) if find(data.books, id) else err("Buku tidak ditemukan", 404)

@app.put("/api/books/<int:id>")
def books_update(id):
    book, b = find(data.books, id), request.get_json(silent=True) or {}
    if not book:
        return err("Buku tidak ditemukan", 404)
    try:
        for k in ("title", "author", "category"):
            book[k] = b.get(k, book[k])
        book["year"] = int(b.get("year", book["year"]))
        book["stock"] = int(b.get("stock", book["stock"]))
    except ValueError:
        return err("year dan stock harus angka")
    return jsonify(book)

@app.delete("/api/books/<int:id>")
def books_delete(id):
    book = find(data.books, id)
    if not book:
        return err("Buku tidak ditemukan", 404)
    if any(l["book_id"] == id and l["status"] == "borrowed" for l in data.loans):
        return err("Buku sedang dipinjam, tidak bisa dihapus", 409)
    data.books.remove(book)
    return jsonify(message="Buku dihapus")


# ---------- members ----------
@app.get("/api/members")
def members_list():
    return jsonify(data.members)

@app.post("/api/members")
def members_create():
    b = request.get_json(silent=True) or {}
    if (m := need(b, ["name", "email"])):
        return err(m)
    mem = {"id": next_id(data.members), "name": b["name"], "email": b["email"],
           "phone": b.get("phone", ""), "status": b.get("status", "active")}
    if mem["status"] not in ("active", "inactive"):
        return err("status harus active/inactive")
    data.members.append(mem)
    return jsonify(mem), 201

@app.get("/api/members/<int:id>")
def members_get(id):
    return jsonify(find(data.members, id)) if find(data.members, id) else err("Anggota tidak ditemukan", 404)

@app.put("/api/members/<int:id>")
def members_update(id):
    mem, b = find(data.members, id), request.get_json(silent=True) or {}
    if not mem:
        return err("Anggota tidak ditemukan", 404)
    if b.get("status", mem["status"]) not in ("active", "inactive"):
        return err("status harus active/inactive")
    for k in ("name", "email", "phone", "status"):
        mem[k] = b.get(k, mem[k])
    return jsonify(mem)

@app.delete("/api/members/<int:id>")
def members_delete(id):
    mem = find(data.members, id)
    if not mem:
        return err("Anggota tidak ditemukan", 404)
    if any(l["member_id"] == id and l["status"] == "borrowed" for l in data.loans):
        return err("Anggota masih punya pinjaman aktif", 409)
    data.members.remove(mem)
    return jsonify(message="Anggota dihapus")

@app.get("/api/members/<int:id>/loans")
def members_loans(id):
    if not find(data.members, id):
        return err("Anggota tidak ditemukan", 404)
    return jsonify([view(l) for l in data.loans if l["member_id"] == id])


# ---------- loans ----------
@app.get("/api/loans")
def loans_list():
    return jsonify([view(l) for l in data.loans])

@app.get("/api/loans/overdue")
def loans_overdue():
    return jsonify([view(l) for l in data.loans if l["status"] == "borrowed" and days_late(l) > 0])

@app.post("/api/loans/borrow")
def loans_borrow():
    """Multi-entity: Member (cek aktif) + Book (cek & kurangi stok) + Loan (buat)."""
    b = request.get_json(silent=True) or {}
    if (m := need(b, ["book_id", "member_id"])):
        return err(m)
    mem, book = find(data.members, int(b["member_id"])), find(data.books, int(b["book_id"]))
    if not mem or not book:
        return err("Anggota/buku tidak ditemukan", 404)
    if mem["status"] != "active":
        return err("Anggota tidak aktif", 400)
    if book["stock"] < 1:
        return err("Stok buku habis", 400)
    book["stock"] -= 1
    loan = {"id": next_id(data.loans), "book_id": book["id"], "member_id": mem["id"],
            "loan_date": date.today().isoformat(),
            "due_date": (date.today() + timedelta(days=LOAN_DAYS)).isoformat(),
            "return_date": None, "status": "borrowed", "fine": 0}
    data.loans.append(loan)
    return jsonify(view(loan)), 201

@app.post("/api/loans/<int:id>/return")
def loans_return(id):
    """Multi-entity: Loan (selesai + denda) + Book (stok +1)."""
    loan = find(data.loans, id)
    if not loan:
        return err("Peminjaman tidak ditemukan", 404)
    if loan["status"] == "returned":
        return err("Buku sudah dikembalikan", 400)
    loan["return_date"] = date.today().isoformat()
    loan["status"] = "returned"
    loan["fine"] = days_late(loan) * FINE_PER_DAY
    book = find(data.books, loan["book_id"])
    if book:
        book["stock"] += 1
    return jsonify(view(loan))

@app.get("/api/loans/<int:id>")
def loans_get(id):
    return jsonify(view(find(data.loans, id))) if find(data.loans, id) else err("Peminjaman tidak ditemukan", 404)

@app.put("/api/loans/<int:id>")
def loans_update(id):
    loan, b = find(data.loans, id), request.get_json(silent=True) or {}
    if not loan:
        return err("Peminjaman tidak ditemukan", 404)
    for k in ("due_date", "fine"):
        if k in b:
            loan[k] = b[k]
    return jsonify(view(loan))

@app.delete("/api/loans/<int:id>")
def loans_delete(id):
    loan = find(data.loans, id)
    if not loan:
        return err("Peminjaman tidak ditemukan", 404)
    if loan["status"] == "borrowed":
        book = find(data.books, loan["book_id"])
        if book:
            book["stock"] += 1
    data.loans.remove(loan)
    return jsonify(message="Peminjaman dihapus")


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=not Config.IS_PRODUCTION)
