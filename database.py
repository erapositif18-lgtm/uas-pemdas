import sqlite3


class Database:
    def __init__(self, db_name="ebook_library.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        """Membuat tabel users & ebooks, migrasi kolom baru, dan mengisi data awal."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Tabel pengguna (Admin & User biasa)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama TEXT NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user'
                )
            """)

            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                cursor.executemany("""
                    INSERT INTO users (nama, username, password, role)
                    VALUES (?, ?, ?, ?)
                """, [
                    ("Administrator", "admin", "admin123", "admin"),
                    ("Mahasiswa Pemdas", "user", "user123", "user"),
                ])

            # Tabel koleksi e-book
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ebooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    judul TEXT NOT NULL,
                    penulis TEXT NOT NULL,
                    kategori TEXT NOT NULL,
                    tahun TEXT NOT NULL,
                    pdf_path TEXT DEFAULT '',
                    cover_path TEXT DEFAULT '',
                    sinopsis TEXT DEFAULT '',
                    highlight TEXT DEFAULT ''
                )
            """)

            # Migrasi aman jika file ebook_library.db lama belum memiliki kolom sinopsis/highlight
            existing_cols = [
                row[1] for row in cursor.execute("PRAGMA table_info(ebooks)").fetchall()
            ]
            if "sinopsis" not in existing_cols:
                cursor.execute("ALTER TABLE ebooks ADD COLUMN sinopsis TEXT DEFAULT ''")
            if "highlight" not in existing_cols:
                cursor.execute("ALTER TABLE ebooks ADD COLUMN highlight TEXT DEFAULT ''")

            cursor.execute("SELECT COUNT(*) FROM ebooks")
            if cursor.fetchone()[0] == 0:
                cursor.execute("""
                    INSERT INTO ebooks (judul, penulis, kategori, tahun, pdf_path, cover_path, sinopsis, highlight)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    "Bicara Itu Ada Seninya",
                    "Oh Su Hyang",
                    "self improvement",
                    "2018",
                    "",
                    "",
                    "Rahasia komunikasi persuasif untuk membangun kesan pertama yang kuat, mengatasi rasa gugup, dan membuat lawan bicara antusias mendengarkan.",
                    "Bab 1: Kekuatan Kesan Pertama dalam 7 Detik|Bab 2: Teknik Bertanya yang Memancing Empati|Bab 3: Seni Negosiasi & Persuasi Tanpa Memaksa"
                ))

            conn.commit()

    # ================= AUTENTIKASI USER =================
    def authenticate(self, username, password):
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT id, nama, username, role FROM users WHERE username = ? AND password = ?",
                (username.strip(), password.strip())
            ).fetchone()
            if row:
                return {"id": row[0], "nama": row[1], "username": row[2], "role": row[3]}
            return None

    def register_user(self, nama, username, password, role="user"):
        try:
            with self.get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, ?)",
                    (nama.strip(), username.strip(), password.strip(), role)
                )
                conn.commit()
            return True, "Registrasi berhasil! Silakan login."
        except sqlite3.IntegrityError:
            return False, "Username sudah digunakan, pilih username lain."

    # ================= DATA E-BOOK =================
    def get_stats(self):
        with self.get_connection() as conn:
            total_books = conn.execute("SELECT COUNT(*) FROM ebooks").fetchone()[0]
            total_cats = conn.execute("SELECT COUNT(DISTINCT kategori) FROM ebooks WHERE kategori != ''").fetchone()[0]
            total_pdfs = conn.execute("SELECT COUNT(*) FROM ebooks WHERE pdf_path != ''").fetchone()[0]
            return total_books, total_cats, total_pdfs

    def get_categories(self):
        categories = ["Semua"]
        with self.get_connection() as conn:
            rows = conn.execute(
                "SELECT DISTINCT kategori FROM ebooks WHERE kategori != ''"
            ).fetchall()
            for row in rows:
                if row[0] not in categories:
                    categories.append(row[0])
        return categories

    def get_books(self, keyword="", category="Semua"):
        search_term = f"%{keyword.strip()}%"
        query = """
            SELECT id, judul, penulis, kategori, tahun, pdf_path, cover_path
            FROM ebooks
            WHERE (judul LIKE ? OR penulis LIKE ?)
        """
        params = [search_term, search_term]

        if category != "Semua":
            query += " AND kategori = ?"
            params.append(category)

        query += " ORDER BY id DESC"

        with self.get_connection() as conn:
            return conn.execute(query, params).fetchall()

    def get_book_detail(self, book_id):
        """Mengambil detail lengkap e-book termasuk sinopsis dan poin highlight."""
        with self.get_connection() as conn:
            row = conn.execute("""
                SELECT id, judul, penulis, kategori, tahun, pdf_path, cover_path, sinopsis, highlight
                FROM ebooks WHERE id = ?
            """, (book_id,)).fetchone()
            return row

    def add_book(self, judul, penulis, kategori, tahun, sinopsis="", highlight=""):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO ebooks (judul, penulis, kategori, tahun, sinopsis, highlight) VALUES (?, ?, ?, ?, ?, ?)",
                (judul, penulis, kategori, tahun, sinopsis, highlight)
            )
            conn.commit()
            return cursor.lastrowid

    def update_book_files(self, book_id, pdf_path, cover_path):
        with self.get_connection() as conn:
            conn.execute(
                "UPDATE ebooks SET pdf_path = ?, cover_path = ? WHERE id = ?",
                (pdf_path, cover_path, book_id)
            )
            conn.commit()

    def update_book(self, book_id, judul, penulis, kategori, tahun, sinopsis=None):
        with self.get_connection() as conn:
            if sinopsis is not None:
                conn.execute(
                    "UPDATE ebooks SET judul = ?, penulis = ?, kategori = ?, tahun = ?, sinopsis = ? WHERE id = ?",
                    (judul, penulis, kategori, tahun, sinopsis, book_id)
                )
            else:
                conn.execute(
                    "UPDATE ebooks SET judul = ?, penulis = ?, kategori = ?, tahun = ? WHERE id = ?",
                    (judul, penulis, kategori, tahun, book_id)
                )
            conn.commit()

    def delete_book(self, book_id):
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT pdf_path, cover_path FROM ebooks WHERE id = ?",
                (book_id,)
            ).fetchone()
            conn.execute("DELETE FROM ebooks WHERE id = ?", (book_id,))
            conn.commit()
            return row if row else ("", "")

    def get_pdf_path(self, book_id):
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT pdf_path FROM ebooks WHERE id = ?",
                (book_id,)
            ).fetchone()
            return row[0] if row else ""