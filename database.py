import sqlite3


class Database:
    def __init__(self, db_name="ebook_library.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        """Membuat tabel ebooks dan mengisi 1 data contoh jika database masih kosong."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ebooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    judul TEXT NOT NULL,
                    penulis TEXT NOT NULL,
                    kategori TEXT NOT NULL,
                    tahun TEXT NOT NULL,
                    pdf_path TEXT DEFAULT '',
                    cover_path TEXT DEFAULT ''
                )
            """)
            cursor.execute("SELECT COUNT(*) FROM ebooks")
            if cursor.fetchone()[0] == 0:
                cursor.execute("""
                    INSERT INTO ebooks (judul, penulis, kategori, tahun, pdf_path, cover_path)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, ("bicara itu ada seninya", "oh su hyang", "self improvement", "2018", "", ""))
            conn.commit()

    def get_categories(self):
        """Mengambil daftar kategori unik untuk tombol filter."""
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
        """Mengambil daftar e-book berdasarkan kata kunci pencarian dan kategori."""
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

    def add_book(self, judul, penulis, kategori, tahun):
        """Menyimpan metadata buku baru dan mengembalikan ID buku tersebut."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO ebooks (judul, penulis, kategori, tahun) VALUES (?, ?, ?, ?)",
                (judul, penulis, kategori, tahun)
            )
            conn.commit()
            return cursor.lastrowid

    def update_book_files(self, book_id, pdf_path, cover_path):
        """Memperbarui lokasi file PDF dan gambar cover berdasarkan ID buku."""
        with self.get_connection() as conn:
            conn.execute(
                "UPDATE ebooks SET pdf_path = ?, cover_path = ? WHERE id = ?",
                (pdf_path, cover_path, book_id)
            )
            conn.commit()

    def update_book(self, book_id, judul, penulis, kategori, tahun):
        """Memperbarui metadata buku yang dipilih."""
        with self.get_connection() as conn:
            conn.execute(
                "UPDATE ebooks SET judul = ?, penulis = ?, kategori = ?, tahun = ? WHERE id = ?",
                (judul, penulis, kategori, tahun, book_id)
            )
            conn.commit()

    def delete_book(self, book_id):
        """Menghapus data buku dan mengembalikan path file PDF & cover untuk dihapus dari folder."""
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT pdf_path, cover_path FROM ebooks WHERE id = ?",
                (book_id,)
            ).fetchone()
            conn.execute("DELETE FROM ebooks WHERE id = ?", (book_id,))
            conn.commit()
            return row if row else ("", "")

    def get_pdf_path(self, book_id):
        """Mengambil lokasi file PDF dari buku yang dipilih."""
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT pdf_path FROM ebooks WHERE id = ?",
                (book_id,)
            ).fetchone()
            return row[0] if row else ""
