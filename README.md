# UAS Pemdas - Aplikasi E-Book (Python + SQLite)

Aplikasi koleksi e-book berbasis Python (Tkinter) yang terhubung ke database SQLite (`ebook_library.db`).
Pengguna dapat melakukan registrasi maupun login dengan role **admin** atau **user**. Admin dapat
menambah, memperbarui, dan menghapus data buku beserta file PDF-nya, sedangkan aplikasi otomatis
merender sampul halaman pertama PDF dan menyediakan pratinjau isi e-book.

## Isi Repository

```text
uas-pemdas/
├── app.py               # program utama (GUI Tkinter & fitur admin/user)
├── database.py          # koneksi, inisialisasi tabel, dan query SQLite
├── ebook_library.db     # file database SQLite
├── uploads_pdf/         # kumpulan file PDF e-book
├── covers/              # gambar sampul hasil ekstrak halaman pertama PDF
├── requirement.txt      # daftar library Python
└── README.md
```

## Prasyarat

- Python 3.10 atau lebih baru
- Git

## Cara Instalasi

### 1. Clone repository
```bash
git clone [https://github.com/prioahmad52-afk/uas-pemdas.git](https://github.com/prioahmad52-afk/uas-pemdas.git)
cd uas-pemdas
```

### 2. Install library
```bash
pip install -r requirement.txt
```
*(Atau install manual jika diperlukan: `pip install pymupdf pillow`)*

### 3. Siapkan database
Database menggunakan **SQLite** (`ebook_library.db`) sehingga tidak memerlukan server tambahan seperti XAMPP.
File database dan tabel awal otomatis dibuat/disiapkan oleh `database.py` saat aplikasi pertama kali dijalankan.

### 4. Jalankan program
```bash
python app.py
```

## Akun Contoh

| Role  | Username | Password |
|-------|----------|----------|
| admin | admin    | admin123 |
| user  | user     | user123  |

## Struktur Database

**users**: `id`, `nama`, `username`, `password`, `role`
**ebooks**: `id`, `judul`, `penulis`, `kategori`, `tahun`, `pdf_path`, `cover_path`, `sinopsis`, `highlight`

File PDF disimpan di folder `uploads_pdf/` dan gambar sampulnya di folder `covers/`, sedangkan lokasi filenya dicatat pada kolom `pdf_path` dan `cover_path`.

## Alur Kerja Tim

```bash
git pull                          # ambil update terbaru sebelum mulai kerja
# ... edit kode atau tambah buku ...
git add .
git commit -m "Jelaskan perubahan"
git push
```

**Penting:** database SQLite tersimpan langsung di file `ebook_library.db`. Jika ada perubahan data
buku, akun, atau struktur tabel, pastikan `ebook_library.db` beserta file baru di folder `uploads_pdf/`
dan `covers/` ikut di-commit dan push, lalu anggota lain cukup menjalankan `git pull`.

## Anggota Tim
- (ubah) Nama - username GitHub