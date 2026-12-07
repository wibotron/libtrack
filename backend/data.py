"""Penyimpanan hardcoded (tanpa database) - sesuai ketentuan Tugas 9."""
from datetime import date, timedelta
from werkzeug.security import generate_password_hash

T = date.today()
d = lambda n: (T + timedelta(days=n)).isoformat()

books = [
    {"id": 1, "title": "Clean Code", "author": "Robert C. Martin", "category": "Programming", "year": 2008, "stock": 2},
    {"id": 2, "title": "Cloud Computing Concepts", "author": "Dan C. Marinescu", "category": "Cloud", "year": 2017, "stock": 1},
    {"id": 3, "title": "Database System Concepts", "author": "Silberschatz", "category": "Database", "year": 2019, "stock": 4},
    {"id": 4, "title": "Designing Data-Intensive Applications", "author": "Martin Kleppmann", "category": "Distributed Systems", "year": 2017, "stock": 3},
]
members = [
    {"id": 1, "name": "Andi Pratama", "email": "andi@mail.com", "phone": "08123456789", "status": "active"},
    {"id": 2, "name": "Siti Rahma", "email": "siti@mail.com", "phone": "08129876543", "status": "active"},
    {"id": 3, "name": "Budi Santoso", "email": "budi@mail.com", "phone": "08135550123", "status": "inactive"},
]
loans = [
    {"id": 1, "book_id": 1, "member_id": 1, "loan_date": d(-4), "due_date": d(3), "return_date": None, "status": "borrowed", "fine": 0},
    {"id": 2, "book_id": 2, "member_id": 2, "loan_date": d(-11), "due_date": d(-4), "return_date": None, "status": "borrowed", "fine": 0},
]
users = [  # demo: admin@libtrack.com / admin123
    {"id": 1, "name": "Petugas Perpustakaan", "email": "admin@libtrack.com",
     "password": generate_password_hash("admin123"), "role": "Petugas"},
]
