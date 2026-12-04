# UAS Pemdas - Aplikasi E-Book (Python + MySQL)

Aplikasi koleksi e-book berbasis Python yang terhubung ke database MySQL (XAMPP).
Pengguna login dengan role **admin** atau **user**. Admin dapat menambah data buku
beserta file PDF-nya.

## Isi Repository

```
uas-pemdas/
├── book.py              # program utama
├── book_admin.py        # (ubah) fitur admin
├── database/
│   └── db_book.sql      # struktur dan data awal database
├── pdf_book/            # kumpulan file PDF e-book
├── requirements.txt     # daftar library Python
└── README.md
```

## Prasyarat

- Python 3.10 atau lebih baru
- XAMPP (modul **Apache** dan **MySQL**)
- Git

## Cara Instalasi

### 1. Clone repository
```bash
git clone https://github.com/erapositif18-lgtm/uas-pemdas.git
cd uas-pemdas
```

### 2. Install library
```bash
pip install -r requirements.txt
```

### 3. Siapkan database
1. Buka XAMPP, lalu **Start** modul **Apache** dan **MySQL**.
2. Buka `http://localhost/phpmyadmin`.
3. Klik **New**, buat database bernama `db_book`.
4. Pilih database `db_book`, buka tab **Import**, pilih file `database/db_book.sql`, lalu klik **Import**.

### 4. Atur koneksi database
Buka `book.py` dan pastikan pengaturan koneksi sesuai XAMPP kamu:

```python
host="localhost"
user="root"
password=""          # kosong untuk XAMPP default
database="db_book"
```

### 5. Jalankan program
```bash
python book.py
```

## Akun Contoh

| Role  | Username | Password |
|-------|----------|----------|
| admin | (ubah)   | (ubah)   |
| user  | (ubah)   | (ubah)   |

## Struktur Database

**users**: `id`, `username`, `password`, `nama_lengkap`, `role`
**book**: `id`, `judul`, `penulis`, `kategori`, `tahun`, `file_pdf`

File PDF disimpan di folder `pdf_book/`, sedangkan nama filenya dicatat di kolom `file_pdf`.

## Alur Kerja Tim

```bash
git pull                          # ambil update terbaru sebelum mulai kerja
# ... edit kode atau tambah buku ...
git add .
git commit -m "Jelaskan perubahan"
git push
```

**Penting:** database MySQL bersifat lokal di tiap laptop. Jika ada perubahan data
atau struktur tabel, ekspor ulang database dari phpMyAdmin ke `database/db_book.sql`,
commit, lalu anggota lain `git pull` dan impor ulang. Jika menambah buku baru,
commit juga file PDF-nya di `pdf_book/`.

## Anggota Tim

- (ubah) Nama - username GitHub
