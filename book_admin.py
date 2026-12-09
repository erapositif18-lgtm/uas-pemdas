import os
import shutil
import uuid
import hashlib
import zlib
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import mysql.connector
from PIL import Image, ImageDraw, ImageTk

# =========================
# DIREKTORI FILE & FOTOs
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(BASE_DIR, "pdf_book")
os.makedirs(PDF_DIR, exist_ok=True)

DEFAULT_FOTO = os.path.join(BASE_DIR, "profil.png")
foto_profil_tk = None  # menyimpan referensi gambar agar tidak terhapus garbage collector

# =========================
# KONFIGURASI DATABASE (XAMPP)
# =========================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",          # default XAMPP: kosong
    "database": "db_book",
    # "port": 3306,          # aktifkan kalau port MySQL di XAMPP berbeda
}

# =========================
# PALET WARNA TEMA UTAMA
# =========================
BG_UTAMA = "#eef2f6"
BG_KARTU = "#ffffff"
BG_SHADOW = "#d8dee9"
BORDER_HALUS = "#e2e8f0"
NAVY_GELAP = "#0f172a"
NAVY_SEDANG = "#1e293b"
BIRU_UTAMA = "#2563eb"
BIRU_HOVER = "#1d4ed8"
TEKS_GELAP = "#0f172a"
TEKS_ABU = "#64748b"
INPUT_BG = "#f8fafc"
MERAH_UTAMA = "#ef4444"
MERAH_HOVER = "#dc2626"
HIJAU_UTAMA = "#10b981"
HIJAU_HOVER = "#059669"


def koneksi():
    return mysql.connector.connect(**DB_CONFIG)


def hash_pw(teks):
    return hashlib.sha256(teks.encode()).hexdigest()


def buat_avatar_bulat(path_gambar, ukuran=82):
    """Memotong gambar persegi menjadi lingkaran rapi dengan anti-aliasing."""
    if not os.path.exists(path_gambar):
        return None
    try:
        img = Image.open(path_gambar).convert("RGBA")
        lebar, tinggi = img.size
        sisi = min(lebar, tinggi)
        kiri = (lebar - sisi) // 2
        atas = 0 if tinggi > lebar else (tinggi - sisi) // 2
        img = img.crop((kiri, atas, kiri + sisi, atas + sisi))

        besar = ukuran * 4
        img = img.resize((besar, besar), Image.Resampling.LANCZOS)

        mask = Image.new("L", (besar, besar), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, besar, besar), fill=255)

        hasil = Image.new("RGBA", (besar, besar), (0, 0, 0, 0))
        hasil.paste(img, (0, 0), mask=mask)
        hasil = hasil.resize((ukuran, ukuran), Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(hasil)
    except Exception:
        return None


def gaya_tombol(btn, bg_normal, bg_hover, fg="white"):
    """Memberikan efek hover halus pada tombol Tkinter."""
    btn.config(
        bg=bg_normal,
        fg=fg,
        activebackground=bg_hover,
        activeforeground=fg,
        bd=0,
        cursor="hand2",
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=bg_hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg_normal))


def buat_entry_modern(parent, show=""):
    """Membuat kotak input dengan border halus dan padding rapi."""
    wrap = tk.Frame(
        parent,
        bg=INPUT_BG,
        highlightbackground="#cbd5e1",
        highlightthickness=1,
    )
    ent = tk.Entry(
        wrap,
        bg=INPUT_BG,
        fg=TEKS_GELAP,
        font=("Segoe UI", 10),
        bd=0,
        show=show,
        insertbackground=TEKS_GELAP,
    )
    ent.pack(fill="x", padx=10, pady=7)
    ent.bind(
        "<FocusIn>",
        lambda e: wrap.config(highlightbackground=BIRU_UTAMA, highlightthickness=2),
    )
    ent.bind(
        "<FocusOut>",
        lambda e: wrap.config(highlightbackground="#cbd5e1", highlightthickness=1),
    )
    return wrap, ent


# =========================
# FUNGSI DATABASE
# =========================
def cek_login(username, password):
    """Kembalikan data user (dict) kalau cocok, None kalau tidak."""
    db = koneksi()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT id, username, nama_lengkap, role FROM users "
            "WHERE username = %s AND password = %s",
            (username, hash_pw(password)),
        )
        return cur.fetchone()
    finally:
        cur.close()
        db.close()


def simpan_user(username, nama, password):
    """Akun baru selalu berole 'user'."""
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, password, nama_lengkap, role) "
            "VALUES (%s, %s, %s, 'user')",
            (username, hash_pw(password), nama),
        )
        db.commit()
    finally:
        cur.close()
        db.close()


def ambil_book(keyword="", kategori=""):
    """Ambil buku; kategori kosong = semua kategori."""
    db = koneksi()
    cur = db.cursor()
    try:
        like = f"%{keyword}%"
        cur.execute(
            "SELECT id, judul, penulis, kategori, tahun, file_pdf FROM book "
            "WHERE (judul LIKE %s OR penulis LIKE %s OR kategori LIKE %s) "
            "AND (%s = '' OR kategori = %s) "
            "ORDER BY judul",
            (like, like, like, kategori, kategori),
        )
        return cur.fetchall()
    finally:
        cur.close()
        db.close()


def ambil_kategori():
    """Daftar kategori unik untuk tombol filter."""
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute(
            "SELECT DISTINCT kategori FROM book "
            "WHERE kategori IS NOT NULL AND kategori <> '' "
            "ORDER BY kategori"
        )
        return [baris[0] for baris in cur.fetchall()]
    finally:
        cur.close()
        db.close()


def tambah_book(judul, penulis, kategori, tahun, file_pdf):
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute(
            "INSERT INTO book (judul, penulis, kategori, tahun, file_pdf) "
            "VALUES (%s, %s, %s, %s, %s)",
            (judul, penulis, kategori, tahun, file_pdf),
        )
        db.commit()
    finally:
        cur.close()
        db.close()


def ubah_book(id_book, judul, penulis, kategori, tahun, file_pdf):
    """Memperbarui data e-book yang dipilih admin."""
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute(
            "UPDATE book SET judul=%s, penulis=%s, kategori=%s, tahun=%s, file_pdf=%s "
            "WHERE id=%s",
            (judul, penulis, kategori, tahun, file_pdf, id_book),
        )
        db.commit()
    finally:
        cur.close()
        db.close()


def ambil_file_pdf(id_book):
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute("SELECT file_pdf FROM book WHERE id = %s", (id_book,))
        baris = cur.fetchone()
        return baris[0] if baris else None
    finally:
        cur.close()
        db.close()


def hapus_book(id_book):
    db = koneksi()
    cur = db.cursor()
    try:
        cur.execute("DELETE FROM book WHERE id = %s", (id_book,))
        db.commit()
    finally:
        cur.close()
        db.close()


# =========================
# STATUS SESI
# =========================
sesi = {"id": None, "username": None, "nama": None, "role": None}
halaman_aktif = "Beranda"

# =========================
# JENDELA UTAMA
# =========================
root = tk.Tk()
root.title("E-Book Library")
root.geometry("860x620")
root.minsize(780, 560)
root.config(bg=BG_UTAMA)

# =========================================================
# FRAME LOGIN (TEMA MODERN CARD)
# =========================================================
login_frame = tk.Frame(root, bg=BG_UTAMA)
login_frame.place(relwidth=1, relheight=1)

shadow_login = tk.Frame(login_frame, bg=BG_SHADOW)
shadow_login.place(relx=0.505, rely=0.508, anchor="center", width=390, height=430)

card_login = tk.Frame(
    login_frame,
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
card_login.place(relx=0.5, rely=0.5, anchor="center", width=390, height=430)

banner_login = tk.Canvas(
    card_login, width=390, height=96, bg=BG_KARTU, highlightthickness=0
)
banner_login.pack(fill="x")
banner_login.create_rectangle(0, 0, 390, 92, fill=NAVY_GELAP, outline="")
banner_login.create_rectangle(0, 92, 390, 96, fill=BIRU_UTAMA, outline="")
banner_login.create_oval(-30, -30, 85, 85, fill=NAVY_SEDANG, outline="")
banner_login.create_oval(310, 15, 420, 120, fill="#1e3a8a", outline="")
banner_login.create_text(
    195, 36, text="E-BOOK LIBRARY", fill="white", font=("Segoe UI", 15, "bold")
)
banner_login.create_text(
    195,
    62,
    text="Masuk untuk mengakses koleksi buku digital",
    fill="#94a3b8",
    font=("Segoe UI", 9),
)

isi_login = tk.Frame(card_login, bg=BG_KARTU)
isi_login.pack(fill="both", expand=True, padx=32, pady=18)

tk.Label(
    isi_login, text="Username", bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 9, "bold")
).pack(anchor="w", pady=(2, 4))
wrap_user, entry_user = buat_entry_modern(isi_login)
wrap_user.pack(fill="x")

tk.Label(
    isi_login, text="Password", bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 9, "bold")
).pack(anchor="w", pady=(12, 4))
wrap_pass, entry_pass = buat_entry_modern(isi_login, show="*")
wrap_pass.pack(fill="x")

var_lihat = tk.BooleanVar()


def toggle_password():
    entry_pass.config(show="" if var_lihat.get() else "*")


tk.Checkbutton(
    isi_login,
    text="Tampilkan password",
    variable=var_lihat,
    command=toggle_password,
    bg=BG_KARTU,
    fg=TEKS_ABU,
    activebackground=BG_KARTU,
    font=("Segoe UI", 9),
    cursor="hand2",
).pack(anchor="w", pady=(8, 14))

btn_login = tk.Button(
    isi_login, text="Masuk ke Aplikasi", font=("Segoe UI", 10, "bold"), pady=9
)
gaya_tombol(btn_login, BIRU_UTAMA, BIRU_HOVER)
btn_login.pack(fill="x")

baris_ke_daftar = tk.Frame(isi_login, bg=BG_KARTU)
baris_ke_daftar.pack(pady=(14, 0))
tk.Label(
    baris_ke_daftar,
    text="Belum punya akun?",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    font=("Segoe UI", 9),
).pack(side="left")
btn_ke_daftar = tk.Button(
    baris_ke_daftar,
    text="Daftar sekarang",
    bg=BG_KARTU,
    fg=BIRU_UTAMA,
    activebackground=BG_KARTU,
    activeforeground=BIRU_HOVER,
    font=("Segoe UI", 9, "bold"),
    bd=0,
    cursor="hand2",
)
btn_ke_daftar.pack(side="left", padx=4)

# =========================================================
# FRAME DAFTAR / REGISTRASI (TEMA MODERN CARD)
# =========================================================
daftar_frame = tk.Frame(root, bg=BG_UTAMA)
daftar_frame.place(relwidth=1, relheight=1)

shadow_daftar = tk.Frame(daftar_frame, bg=BG_SHADOW)
shadow_daftar.place(relx=0.505, rely=0.508, anchor="center", width=410, height=510)

card_daftar = tk.Frame(
    daftar_frame,
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
card_daftar.place(relx=0.5, rely=0.5, anchor="center", width=410, height=510)

banner_daftar = tk.Canvas(
    card_daftar, width=410, height=84, bg=BG_KARTU, highlightthickness=0
)
banner_daftar.pack(fill="x")
banner_daftar.create_rectangle(0, 0, 410, 80, fill=NAVY_GELAP, outline="")
banner_daftar.create_rectangle(0, 80, 410, 84, fill=BIRU_UTAMA, outline="")
banner_daftar.create_oval(-25, -25, 75, 75, fill=NAVY_SEDANG, outline="")
banner_daftar.create_text(
    205, 30, text="BUAT AKUN BARU", fill="white", font=("Segoe UI", 14, "bold")
)
banner_daftar.create_text(
    205,
    54,
    text="Lengkapi data di bawah untuk mendaftar",
    fill="#94a3b8",
    font=("Segoe UI", 9),
)

isi_daftar = tk.Frame(card_daftar, bg=BG_KARTU)
isi_daftar.pack(fill="both", expand=True, padx=32, pady=14)

tk.Label(
    isi_daftar,
    text="Nama Lengkap",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    font=("Segoe UI", 9, "bold"),
).pack(anchor="w", pady=(2, 3))
w_reg_nama, reg_nama = buat_entry_modern(isi_daftar)
w_reg_nama.pack(fill="x")

tk.Label(
    isi_daftar, text="Username", bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 9, "bold")
).pack(anchor="w", pady=(8, 3))
w_reg_user, reg_user = buat_entry_modern(isi_daftar)
w_reg_user.pack(fill="x")

tk.Label(
    isi_daftar,
    text="Password (min. 6 karakter)",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    font=("Segoe UI", 9, "bold"),
).pack(anchor="w", pady=(8, 3))
w_reg_pass, reg_pass = buat_entry_modern(isi_daftar, show="*")
w_reg_pass.pack(fill="x")

tk.Label(
    isi_daftar,
    text="Ulangi Password",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    font=("Segoe UI", 9, "bold"),
).pack(anchor="w", pady=(8, 3))
w_reg_pass2, reg_pass2 = buat_entry_modern(isi_daftar, show="*")
w_reg_pass2.pack(fill="x")

btn_daftar = tk.Button(
    isi_daftar, text="Daftar Akun", font=("Segoe UI", 10, "bold"), pady=9
)
gaya_tombol(btn_daftar, BIRU_UTAMA, BIRU_HOVER)
btn_daftar.pack(fill="x", pady=(16, 8))

btn_ke_login = tk.Button(
    isi_daftar,
    text="← Kembali ke Halaman Login",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    activebackground=BG_KARTU,
    activeforeground=TEKS_GELAP,
    font=("Segoe UI", 9, "bold"),
    bd=0,
    cursor="hand2",
)
btn_ke_login.pack()

# =========================================================
# FRAME APLIKASI (NAVBAR + HALAMAN)
# =========================================================
app_frame = tk.Frame(root, bg=BG_UTAMA)
app_frame.place(relwidth=1, relheight=1)

# Navbar Modern Gelap dengan Aksen Biru
navbar = tk.Frame(app_frame, bg=NAVY_GELAP, height=54)
navbar.pack(side="top", fill="x")
navbar.pack_propagate(False)

tk.Frame(app_frame, bg=BIRU_UTAMA, height=3).pack(side="top", fill="x")

brand_box = tk.Frame(navbar, bg=NAVY_GELAP)
brand_box.pack(side="left", padx=(18, 24))
tk.Label(
    brand_box,
    text="📚 E-BOOK",
    bg=NAVY_GELAP,
    fg="white",
    font=("Segoe UI", 13, "bold"),
).pack(side="left")

konten = tk.Frame(app_frame, bg=BG_UTAMA)
konten.pack(fill="both", expand=True)

menu_list = ("Beranda", "Koleksi", "Account")
halaman = {}
for nama in menu_list:
    f = tk.Frame(konten, bg=BG_UTAMA)
    f.place(relwidth=1, relheight=1)
    halaman[nama] = f

# =========================================================
# ----- HALAMAN BERANDA (SELARAS TEMA KARTU) -----
# =========================================================
shadow_beranda = tk.Frame(halaman["Beranda"], bg=BG_SHADOW)
shadow_beranda.place(relx=0.504, rely=0.486, anchor="center", width=560, height=340)

card_beranda = tk.Frame(
    halaman["Beranda"],
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
card_beranda.place(relx=0.5, rely=0.48, anchor="center", width=560, height=340)

banner_beranda = tk.Canvas(
    card_beranda, width=560, height=110, bg=BG_KARTU, highlightthickness=0
)
banner_beranda.pack(fill="x")
banner_beranda.create_rectangle(0, 0, 560, 106, fill=NAVY_GELAP, outline="")
banner_beranda.create_rectangle(0, 106, 560, 110, fill=BIRU_UTAMA, outline="")
banner_beranda.create_oval(-35, -35, 110, 110, fill=NAVY_SEDANG, outline="")
banner_beranda.create_oval(455, 10, 595, 145, fill="#1e3a8a", outline="")
banner_beranda.create_text(
    280,
    34,
    text="BERANDA PERPUSTAKAAN DIGITAL",
    fill="#93c5fd",
    font=("Segoe UI", 9, "bold"),
)
sapaan_canvas_id = banner_beranda.create_text(
    280,
    68,
    text="Selamat datang!",
    fill="white",
    font=("Segoe UI", 17, "bold"),
)

isi_beranda = tk.Frame(card_beranda, bg=BG_KARTU)
isi_beranda.pack(fill="both", expand=True, padx=32, pady=20)

tk.Label(
    isi_beranda,
    text="Jelajahi ribuan koleksi e-book pilihan, baca langsung dalam format PDF,\n"
    "dan kelola profil akun Anda dengan mudah dalam satu aplikasi.",
    bg=BG_KARTU,
    fg=TEKS_ABU,
    font=("Segoe UI", 10),
    justify="center",
).pack(pady=(4, 18))

# Ringkasan Statistik Cepat di Beranda
stat_bar = tk.Frame(isi_beranda, bg=BG_KARTU)
stat_bar.pack(fill="x", pady=(0, 18))
stat_bar.columnconfigure((0, 1), weight=1)

box_stat1 = tk.Frame(
    stat_bar, bg=INPUT_BG, highlightbackground=BORDER_HALUS, highlightthickness=1
)
box_stat1.grid(row=0, column=0, sticky="ew", padx=(0, 8), ipady=8)
lbl_total_buku = tk.Label(
    box_stat1, text="0", bg=INPUT_BG, fg=BIRU_UTAMA, font=("Segoe UI", 16, "bold")
)
lbl_total_buku.pack()
tk.Label(
    box_stat1, text="Total Koleksi E-book", bg=INPUT_BG, fg=TEKS_ABU, font=("Segoe UI", 8)
).pack()

box_stat2 = tk.Frame(
    stat_bar, bg=INPUT_BG, highlightbackground=BORDER_HALUS, highlightthickness=1
)
box_stat2.grid(row=0, column=1, sticky="ew", padx=(8, 0), ipady=8)
lbl_total_kat = tk.Label(
    box_stat2, text="0", bg=INPUT_BG, fg=NAVY_GELAP, font=("Segoe UI", 16, "bold")
)
lbl_total_kat.pack()
tk.Label(
    box_stat2, text="Kategori Tersedia", bg=INPUT_BG, fg=TEKS_ABU, font=("Segoe UI", 8)
).pack()

btn_mulai_baca = tk.Button(
    isi_beranda,
    text="Buka Koleksi E-book →",
    font=("Segoe UI", 10, "bold"),
    padx=22,
    pady=9,
)
gaya_tombol(btn_mulai_baca, BIRU_UTAMA, BIRU_HOVER)
btn_mulai_baca.pack()

# =========================================================
# ----- HALAMAN KOLEKSI (KARTU BUKU MODERN + ADMIN) -----
# =========================================================
WARNA_LATAR = BG_UTAMA
WARNA_BORDER = BORDER_HALUS
WARNA_PILIH = BIRU_UTAMA
LEBAR_KARTU = 170
TINGGI_KARTU = 200
TINGGI_COVER = 102
JARAK = 10

PALET_COVER = [
    ("#dbeafe", "#1e3a8a"),  # biru
    ("#e0e7ff", "#312e81"),  # indigo
    ("#d1fae5", "#064e3b"),  # emerald
    ("#fef3c7", "#78350f"),  # amber
    ("#fce7f3", "#831843"),  # pink
    ("#e0f2fe", "#0c4a6e"),  # sky
    ("#ede9fe", "#4c1d95"),  # violet
]

kategori_aktif = {"nilai": ""}
kartu_terpilih = {"id": None}
daftar_kartu = []
kartu_by_id = {}
data_buku = {}
kolom_aktif = [0]
chip_tombol = {}

# Header Koleksi & Pencarian dalam Kartu Rapi
header_koleksi = tk.Frame(
    halaman["Koleksi"],
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
header_koleksi.pack(fill="x", padx=14, pady=(12, 6))

baris_atas_kol = tk.Frame(header_koleksi, bg=BG_KARTU)
baris_atas_kol.pack(fill="x", padx=14, pady=(10, 6))

tk.Label(
    baris_atas_kol,
    text="Koleksi E-book",
    bg=BG_KARTU,
    fg=TEKS_GELAP,
    font=("Segoe UI", 15, "bold"),
).pack(side="left")

lbl_mode = tk.Label(
    baris_atas_kol,
    text="",
    bg="#eff6ff",
    fg=BIRU_HOVER,
    font=("Segoe UI", 8, "bold"),
    padx=10,
    pady=3,
)
lbl_mode.pack(side="left", padx=12)

# Kotak Cari + Tombol Aksi di sisi kanan header
bar_cari = tk.Frame(baris_atas_kol, bg=BG_KARTU)
bar_cari.pack(side="right")

wrap_cari = tk.Frame(
    bar_cari, bg=INPUT_BG, highlightbackground="#cbd5e1", highlightthickness=1
)
wrap_cari.pack(side="left", padx=(0, 6))
entry_cari = tk.Entry(
    wrap_cari,
    width=24,
    bg=INPUT_BG,
    fg=TEKS_GELAP,
    font=("Segoe UI", 9),
    bd=0,
)
entry_cari.pack(padx=8, pady=5)

btn_cari = tk.Button(bar_cari, text="Cari", font=("Segoe UI", 9, "bold"), padx=12, pady=5)
gaya_tombol(btn_cari, NAVY_GELAP, NAVY_SEDANG)
btn_cari.pack(side="left", padx=(0, 6))

btn_buka_pdf = tk.Button(
    bar_cari, text="📖 Buka PDF", font=("Segoe UI", 9, "bold"), padx=12, pady=5
)
gaya_tombol(btn_buka_pdf, BIRU_UTAMA, BIRU_HOVER)
btn_buka_pdf.pack(side="left")

# Baris Filter Chip Kategori
chip_bar = tk.Frame(header_koleksi, bg=BG_KARTU)
chip_bar.pack(fill="x", padx=14, pady=(2, 10))
lbl_jumlah = tk.Label(
    chip_bar, text="", bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 9, "bold")
)
lbl_jumlah.pack(side="right")
chip_isi = tk.Frame(chip_bar, bg=BG_KARTU)
chip_isi.pack(side="left")

# Area Grid Kartu Buku
area_kartu = tk.Frame(halaman["Koleksi"], bg=BG_UTAMA)
area_kartu.pack(fill="both", expand=True, padx=14, pady=(2, 8))

kanvas = tk.Canvas(
    area_kartu, bg=WARNA_LATAR, highlightthickness=0, yscrollincrement=20
)
scroll = ttk.Scrollbar(area_kartu, orient="vertical", command=kanvas.yview)
kanvas.configure(yscrollcommand=scroll.set)
scroll.pack(side="right", fill="y")
kanvas.pack(side="left", fill="both", expand=True)

isi_kartu = tk.Frame(kanvas, bg=WARNA_LATAR)
jendela_isi = kanvas.create_window((0, 0), window=isi_kartu, anchor="nw")

# Panel Kelola E-book (Khusus Admin) dengan Tema Kartu Modern
pdf_terpilih = {"path": None}

form_admin = tk.Frame(
    halaman["Koleksi"],
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)

header_admin = tk.Frame(form_admin, bg=NAVY_GELAP, height=28)
header_admin.pack(fill="x")
header_admin.pack_propagate(False)
tk.Label(
    header_admin,
    text="  ⚙ PANEL KELOLA E-BOOK (KHUSUS ADMIN)",
    bg=NAVY_GELAP,
    fg="white",
    font=("Segoe UI", 8, "bold"),
).pack(side="left", pady=4)

grid_admin = tk.Frame(form_admin, bg=BG_KARTU)
grid_admin.pack(fill="x", padx=12, pady=8)

in_judul = tk.Entry(
    grid_admin, width=24, bg=INPUT_BG, fg=TEKS_GELAP, font=("Segoe UI", 9), relief="solid", bd=1
)
in_penulis = tk.Entry(
    grid_admin, width=16, bg=INPUT_BG, fg=TEKS_GELAP, font=("Segoe UI", 9), relief="solid", bd=1
)
in_kategori = ttk.Combobox(
    grid_admin,
    width=16,
    values=("Self Improvement", "Novel"),
    state="readonly",
    font=("Segoe UI", 9),
)
in_tahun = tk.Entry(
    grid_admin, width=7, bg=INPUT_BG, fg=TEKS_GELAP, font=("Segoe UI", 9), relief="solid", bd=1
)

for i, (teks, widget) in enumerate([
    ("Judul Buku", in_judul),
    ("Penulis", in_penulis),
    ("Kategori", in_kategori),
    ("Tahun", in_tahun),
]):
    tk.Label(
        grid_admin, text=teks, bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 8, "bold")
    ).grid(row=0, column=i, padx=4, sticky="w")
    widget.grid(row=1, column=i, padx=4, pady=(2, 6), ipady=3)

btn_pilih_pdf = tk.Button(
    grid_admin, text="📎 Pilih PDF", font=("Segoe UI", 8, "bold"), padx=10, pady=4
)
gaya_tombol(btn_pilih_pdf, "#e2e8f0", "#cbd5e1", fg=TEKS_GELAP)
btn_pilih_pdf.grid(row=2, column=0, padx=4, pady=2, sticky="w")

lbl_pdf = tk.Label(
    grid_admin, text="Belum ada file PDF", bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 8)
)
lbl_pdf.grid(row=2, column=1, columnspan=3, sticky="w", padx=4)

btn_tambah_buku = tk.Button(
    grid_admin, text="+ Tambah Buku", font=("Segoe UI", 9, "bold"), padx=12, pady=4
)
gaya_tombol(btn_tambah_buku, HIJAU_UTAMA, HIJAU_HOVER)
btn_tambah_buku.grid(row=1, column=4, padx=6)

btn_update_buku = tk.Button(
    grid_admin, text="✏ Update Buku", font=("Segoe UI", 9, "bold"), padx=12, pady=4
)
gaya_tombol(btn_update_buku, BIRU_UTAMA, BIRU_HOVER)
btn_update_buku.grid(row=2, column=4, padx=6, sticky="w")

btn_hapus_buku = tk.Button(
    grid_admin, text="🗑 Hapus Terpilih", font=("Segoe UI", 9, "bold"), padx=12, pady=4
)
gaya_tombol(btn_hapus_buku, MERAH_UTAMA, MERAH_HOVER)
btn_hapus_buku.grid(row=2, column=5, padx=4, sticky="w")

# =========================================================
# ----- HALAMAN ACCOUNT (FOTO PROFIL + DESAIN ELEGAN) -----
# =========================================================
shadow_card = tk.Frame(halaman["Account"], bg=BG_SHADOW)
shadow_card.place(relx=0.505, rely=0.508, anchor="center", width=430, height=390)

card_account = tk.Frame(
    halaman["Account"],
    bg=BG_KARTU,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
card_account.place(relx=0.5, rely=0.5, anchor="center", width=430, height=390)

canvas_header = tk.Canvas(
    card_account, width=430, height=136, bg=BG_KARTU, highlightthickness=0
)
canvas_header.pack(fill="x")

canvas_header.create_rectangle(0, 0, 430, 90, fill=NAVY_GELAP, outline="")
canvas_header.create_rectangle(0, 86, 430, 90, fill=BIRU_UTAMA, outline="")
canvas_header.create_oval(-35, -35, 95, 95, fill=NAVY_SEDANG, outline="")
canvas_header.create_oval(345, 10, 465, 130, fill="#1e3a8a", outline="")

canvas_header.create_text(
    215,
    22,
    text="PROFIL PENGGUNA",
    fill="#94a3b8",
    font=("Segoe UI", 9, "bold"),
)

canvas_header.create_oval(170, 40, 260, 130, fill="white", outline="")
avatar_bg_id = canvas_header.create_oval(
    174, 44, 256, 126, fill=BIRU_UTAMA, outline=""
)
avatar_text_id = canvas_header.create_text(
    215, 85, text="?", fill="white", font=("Segoe UI", 24, "bold")
)
avatar_img_id = canvas_header.create_image(215, 85, image=None)


def pasang_foto_profil(path_file):
    """Memuat foto ke dalam avatar lingkaran; fallback ke inisial jika file tidak ada."""
    global foto_profil_tk
    img_bulat = buat_avatar_bulat(path_file, ukuran=82)
    if img_bulat is not None:
        foto_profil_tk = img_bulat
        canvas_header.itemconfig(avatar_img_id, image=foto_profil_tk)
        canvas_header.itemconfig(avatar_text_id, state="hidden")
        canvas_header.itemconfig(avatar_bg_id, state="hidden")
    else:
        foto_profil_tk = None
        canvas_header.itemconfig(avatar_img_id, image="")
        canvas_header.itemconfig(avatar_text_id, state="normal")
        canvas_header.itemconfig(avatar_bg_id, state="normal")


def pilih_foto_baru():
    file_dipilih = filedialog.askopenfilename(
        title="Pilih Foto Profil",
        filetypes=[("File Gambar", "*.png *.jpg *.jpeg *.webp *.bmp")],
    )
    if file_dipilih:
        pasang_foto_profil(file_dipilih)


pasang_foto_profil(DEFAULT_FOTO)

lbl_nama_utama = tk.Label(
    card_account,
    text="Nama Pengguna",
    bg=BG_KARTU,
    fg=TEKS_GELAP,
    font=("Segoe UI", 16, "bold"),
)
lbl_nama_utama.pack(pady=(0, 4))

lbl_role_badge = tk.Label(
    card_account,
    text="● USER",
    bg="#eff6ff",
    fg=BIRU_HOVER,
    font=("Segoe UI", 8, "bold"),
    padx=12,
    pady=3,
)
lbl_role_badge.pack(pady=(0, 12))

info_box = tk.Frame(
    card_account,
    bg=INPUT_BG,
    highlightbackground=BORDER_HALUS,
    highlightthickness=1,
)
info_box.pack(fill="x", padx=32, pady=4)
info_box.columnconfigure(1, weight=1)

tk.Label(
    info_box,
    text="Nama Lengkap",
    bg=INPUT_BG,
    fg=TEKS_ABU,
    font=("Segoe UI", 9),
).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 6))

lbl_nama_val = tk.Label(
    info_box,
    text="-",
    bg=INPUT_BG,
    fg=TEKS_GELAP,
    font=("Segoe UI", 10, "bold"),
)
lbl_nama_val.grid(row=0, column=1, sticky="e", padx=14, pady=(10, 6))

tk.Frame(info_box, bg=BORDER_HALUS, height=1).grid(
    row=1, column=0, columnspan=2, sticky="ew", padx=14
)

tk.Label(
    info_box,
    text="Username",
    bg=INPUT_BG,
    fg=TEKS_ABU,
    font=("Segoe UI", 9),
).grid(row=2, column=0, sticky="w", padx=14, pady=(6, 10))

lbl_username_val = tk.Label(
    info_box,
    text="-",
    bg=INPUT_BG,
    fg=BIRU_UTAMA,
    font=("Segoe UI", 10, "bold"),
)
lbl_username_val.grid(row=2, column=1, sticky="e", padx=14, pady=(6, 10))

# =========================
# FUNGSI KOLEKSI & NAVBAR
# =========================
tombol = {}


def perbarui_statistik_beranda():
    try:
        semua_buku = ambil_book("", "")
        semua_kat = ambil_kategori()
        lbl_total_buku.config(text=str(len(semua_buku)))
        lbl_total_kat.config(text=str(len(semua_kat)))
    except mysql.connector.Error:
        lbl_total_buku.config(text="-")
        lbl_total_kat.config(text="-")


def warna_kategori(kategori):
    return PALET_COVER[zlib.crc32(str(kategori).lower().encode()) % len(PALET_COVER)]


def potong(teks, n):
    teks = "" if teks is None else str(teks)
    return teks if len(teks) <= n else teks[: n - 1] + "…"


def di_dalam(widget, induk):
    return widget is not None and (
        str(widget) == str(induk) or str(widget).startswith(str(induk) + ".")
    )


def semua_widget(w):
    yield w
    for anak in w.winfo_children():
        yield from semua_widget(anak)


def warna_border(id_book):
    return WARNA_PILIH if kartu_terpilih["id"] == id_book else WARNA_BORDER


def pilih_kartu(id_book):
    sebelumnya = kartu_terpilih["id"]
    kartu_terpilih["id"] = id_book
    for id_lama in (sebelumnya, id_book):
        kartu = kartu_by_id.get(id_lama)
        if kartu is not None:
            kartu.config(highlightbackground=warna_border(id_lama))

    # Jika admin memilih kartu, data buku otomatis masuk ke form untuk diedit.
    if sesi["role"] == "admin" and id_book in data_buku:
        buku = data_buku[id_book]
        for widget, nilai in zip(
            (in_judul, in_penulis, in_tahun),
            (buku[1], buku[2], buku[4]),
        ):
            widget.delete(0, "end")
            widget.insert(0, "" if nilai is None else str(nilai))

        in_kategori.set(buku[3] or "")
        pdf_terpilih["path"] = None
        lbl_pdf.config(text="PDF lama dipertahankan jika tidak memilih PDF baru", fg=TEKS_ABU)


def buat_kartu(buku):
    id_book, judul, penulis, kategori, tahun, file_pdf = buku
    judul, penulis, kategori, tahun = [
        "" if v is None else v for v in (judul, penulis, kategori, tahun)
    ]
    warna_bg, warna_fg = warna_kategori(kategori)

    kartu = tk.Frame(
        isi_kartu,
        bg=BG_KARTU,
        width=LEBAR_KARTU,
        height=TINGGI_KARTU,
        highlightthickness=2,
        highlightbackground=warna_border(id_book),
        cursor="hand2",
    )
    kartu.pack_propagate(False)

    cover = tk.Frame(kartu, bg=warna_bg, height=TINGGI_COVER)
    cover.pack(fill="x")
    cover.pack_propagate(False)
    tk.Label(
        cover,
        text=potong(judul, 58),
        bg=warna_bg,
        fg=warna_fg,
        font=("Segoe UI", 10, "bold"),
        wraplength=LEBAR_KARTU - 20,
        justify="left",
        anchor="sw",
    ).pack(fill="both", expand=True, padx=10, pady=8)

    info = tk.Frame(kartu, bg=BG_KARTU)
    info.pack(fill="both", expand=True, padx=10, pady=7)
    tk.Label(
        info,
        text=potong(penulis, 24),
        bg=BG_KARTU,
        fg=TEKS_ABU,
        font=("Segoe UI", 8),
        anchor="w",
    ).pack(fill="x")

    baris = tk.Frame(info, bg=BG_KARTU)
    baris.pack(fill="x", pady=(6, 0))
    if kategori:
        tk.Label(
            baris,
            text=potong(kategori, 13),
            bg="#eff6ff",
            fg=BIRU_HOVER,
            font=("Segoe UI", 7, "bold"),
            padx=6,
            pady=1,
        ).pack(side="left")
    tk.Label(
        baris, text=tahun, bg=BG_KARTU, fg=TEKS_ABU, font=("Segoe UI", 8)
    ).pack(side="right")

    tk.Label(
        info,
        text="● PDF Tersedia" if file_pdf else "○ Belum ada PDF",
        bg=BG_KARTU,
        fg=HIJAU_HOVER if file_pdf else "#94a3b8",
        font=("Segoe UI", 8, "bold" if file_pdf else "normal"),
        anchor="w",
    ).pack(fill="x", pady=(6, 0))

    def masuk(e):
        if kartu_terpilih["id"] != id_book:
            kartu.config(highlightbackground="#93c5fd")

    def keluar(e):
        x, y = kartu.winfo_pointerxy()
        if not di_dalam(kartu.winfo_containing(x, y), kartu):
            kartu.config(highlightbackground=warna_border(id_book))

    for w in semua_widget(kartu):
        w.bind("<Enter>", masuk)
        w.bind("<Leave>", keluar)
        w.bind("<Button-1>", lambda e, i=id_book: pilih_kartu(i))
        w.bind("<Double-Button-1>", lambda e: buka_pdf())

    return kartu


def susun_kartu(paksa=False):
    if not daftar_kartu:
        return
    lebar = kanvas.winfo_width()
    n_kolom = max(1, lebar // (LEBAR_KARTU + 2 * JARAK))
    if n_kolom == kolom_aktif[0] and not paksa:
        return
    kolom_aktif[0] = n_kolom
    for c in range(20):
        isi_kartu.grid_columnconfigure(c, weight=1 if c < n_kolom else 0)
    for i, kartu in enumerate(daftar_kartu):
        kartu.grid(
            row=i // n_kolom,
            column=i % n_kolom,
            padx=JARAK,
            pady=JARAK,
            sticky="n",
        )


def muat_koleksi(keyword=""):
    for w in isi_kartu.winfo_children():
        w.destroy()
    daftar_kartu.clear()
    kartu_by_id.clear()
    data_buku.clear()
    for c in range(20):
        isi_kartu.grid_columnconfigure(c, weight=0)

    try:
        data = ambil_book(keyword, kategori_aktif["nilai"])
    except mysql.connector.Error as e:
        messagebox.showerror("Error Database", f"Gagal memuat koleksi:\n{e}")
        return

    lbl_jumlah.config(text=f"{len(data)} e-book ditemukan")
    kanvas.yview_moveto(0)

    if not data:
        kartu_terpilih["id"] = None
        isi_kartu.grid_columnconfigure(0, weight=1)
        tk.Label(
            isi_kartu,
            text="Belum ada e-book yang cocok.",
            bg=WARNA_LATAR,
            fg=TEKS_ABU,
            font=("Segoe UI", 11),
        ).grid(row=0, column=0, pady=40)
        return

    for buku in data:
        kartu = buat_kartu(buku)
        daftar_kartu.append(kartu)
        kartu_by_id[buku[0]] = kartu
        data_buku[buku[0]] = buku
    if kartu_terpilih["id"] not in kartu_by_id:
        kartu_terpilih["id"] = None
    kolom_aktif[0] = 0
    kanvas.update_idletasks()
    susun_kartu()


def perbarui_chip():
    for nilai, b in chip_tombol.items():
        aktif = nilai == kategori_aktif["nilai"]
        b.config(
            bg=BIRU_UTAMA if aktif else INPUT_BG,
            fg="white" if aktif else TEKS_GELAP,
        )


def pilih_kategori(nilai):
    kategori_aktif["nilai"] = nilai
    perbarui_chip()
    muat_koleksi(entry_cari.get().strip())


def muat_kategori():
    for w in chip_isi.winfo_children():
        w.destroy()
    chip_tombol.clear()
    try:
        daftar = ambil_kategori()
    except mysql.connector.Error:
        daftar = []
    if kategori_aktif["nilai"] not in daftar:
        kategori_aktif["nilai"] = ""
    for nilai in [""] + daftar:
        b = tk.Button(
            chip_isi,
            text=nilai or "Semua",
            bd=0,
            padx=11,
            pady=3,
            font=("Segoe UI", 8, "bold"),
            activebackground=BIRU_HOVER,
            activeforeground="white",
            cursor="hand2",
            command=lambda n=nilai: pilih_kategori(n),
        )
        b.pack(side="left", padx=3)
        chip_tombol[nilai] = b
    perbarui_chip()


def ke_ukuran_kanvas(event):
    kanvas.itemconfigure(jendela_isi, width=event.width)
    susun_kartu()


def ke_ukuran_isi(event):
    kanvas.configure(scrollregion=kanvas.bbox("all"))


def gulir(event):
    x, y = root.winfo_pointerxy()
    if di_dalam(root.winfo_containing(x, y), kanvas):
        kanvas.yview_scroll(-3 if event.delta > 0 else 3, "units")


kanvas.bind("<Configure>", ke_ukuran_kanvas)
isi_kartu.bind("<Configure>", ke_ukuran_isi)
root.bind_all("<MouseWheel>", gulir)


def atur_akses_koleksi():
    if sesi["role"] == "admin":
        form_admin.pack(side="bottom", fill="x", padx=14, pady=(0, 10), before=area_kartu)
        lbl_mode.config(text="● MODE ADMIN", bg="#fef2f2", fg=MERAH_HOVER)
    else:
        form_admin.pack_forget()
        lbl_mode.config(text="● MODE PEMBACA", bg="#eff6ff", fg=BIRU_HOVER)


def pilih_pdf():
    path = filedialog.askopenfilename(
        title="Pilih file PDF",
        filetypes=[("File PDF", "*.pdf")],
    )
    if path:
        pdf_terpilih["path"] = path
        lbl_pdf.config(text=os.path.basename(path), fg=TEKS_GELAP)


def aksi_tambah():
    if sesi["role"] != "admin":
        messagebox.showerror("Akses ditolak", "Hanya admin yang boleh menambah e-book.")
        return

    judul = in_judul.get().strip()
    penulis = in_penulis.get().strip()
    kategori = in_kategori.get().strip()
    tahun = in_tahun.get().strip()
    sumber = pdf_terpilih["path"]

    if not (judul and penulis and kategori):
        messagebox.showwarning(
            "Peringatan", "Judul, penulis, dan kategori wajib diisi!"
        )
        return
    if kategori not in ("Self Improvement", "Novel"):
        messagebox.showwarning("Peringatan", "Pilih kategori Self Improvement atau Novel.")
        return
    if tahun and not tahun.isdigit():
        messagebox.showwarning("Peringatan", "Tahun harus berupa angka.")
        return
    if sumber and not sumber.lower().endswith(".pdf"):
        messagebox.showwarning("Peringatan", "File harus berformat PDF.")
        return

    nama_file = None
    if sumber:
        try:
            os.makedirs(PDF_DIR, exist_ok=True)
            nama_file = f"{uuid.uuid4().hex[:8]}_{os.path.basename(sumber)}"
            shutil.copy2(sumber, os.path.join(PDF_DIR, nama_file))
        except OSError as e:
            messagebox.showerror("Error File", f"Gagal menyalin PDF:\n{e}")
            return

    try:
        tambah_book(
            judul, penulis, kategori, int(tahun) if tahun else None, nama_file
        )
    except mysql.connector.Error as e:
        if nama_file:
            try:
                os.remove(os.path.join(PDF_DIR, nama_file))
            except OSError:
                pass
        messagebox.showerror("Error Database", f"Gagal menambah e-book:\n{e}")
        return

    for e in (in_judul, in_penulis, in_tahun):
        e.delete(0, "end")
    in_kategori.set("")
    kartu_terpilih["id"] = None
    pdf_terpilih["path"] = None
    lbl_pdf.config(text="Belum ada file PDF", fg=TEKS_ABU)
    kategori_aktif["nilai"] = ""
    muat_kategori()
    muat_koleksi()
    perbarui_statistik_beranda()


def aksi_update():
    if sesi["role"] != "admin":
        messagebox.showerror("Akses ditolak", "Hanya admin yang boleh mengubah e-book.")
        return

    id_book = kartu_terpilih["id"]
    if id_book is None:
        messagebox.showwarning("Peringatan", "Pilih kartu buku yang ingin diubah terlebih dahulu.")
        return

    judul = in_judul.get().strip()
    penulis = in_penulis.get().strip()
    kategori = in_kategori.get().strip()
    tahun = in_tahun.get().strip()
    sumber = pdf_terpilih["path"]

    if not (judul and penulis and kategori):
        messagebox.showwarning("Peringatan", "Judul, penulis, dan kategori wajib diisi!")
        return
    if kategori not in ("Self Improvement", "Novel"):
        messagebox.showwarning("Peringatan", "Pilih kategori Self Improvement atau Novel.")
        return
    if tahun and not tahun.isdigit():
        messagebox.showwarning("Peringatan", "Tahun harus berupa angka.")
        return
    if sumber and not sumber.lower().endswith(".pdf"):
        messagebox.showwarning("Peringatan", "File harus berformat PDF.")
        return

    nama_file_lama = data_buku[id_book][5]
    nama_file_baru = nama_file_lama

    if sumber:
        try:
            os.makedirs(PDF_DIR, exist_ok=True)
            nama_file_baru = f"{uuid.uuid4().hex[:8]}_{os.path.basename(sumber)}"
            shutil.copy2(sumber, os.path.join(PDF_DIR, nama_file_baru))
        except OSError as e:
            messagebox.showerror("Error File", f"Gagal menyalin PDF baru:\n{e}")
            return

    try:
        ubah_book(
            id_book,
            judul,
            penulis,
            kategori,
            int(tahun) if tahun else None,
            nama_file_baru,
        )
    except mysql.connector.Error as e:
        if sumber and nama_file_baru:
            try:
                os.remove(os.path.join(PDF_DIR, nama_file_baru))
            except OSError:
                pass
        messagebox.showerror("Error Database", f"Gagal memperbarui e-book:\n{e}")
        return

    if sumber and nama_file_lama and nama_file_lama != nama_file_baru:
        try:
            os.remove(os.path.join(PDF_DIR, nama_file_lama))
        except OSError:
            pass

    pdf_terpilih["path"] = None
    lbl_pdf.config(text="Belum ada file PDF", fg=TEKS_ABU)
    muat_kategori()
    muat_koleksi(entry_cari.get().strip())
    perbarui_statistik_beranda()
    messagebox.showinfo("Berhasil", "Data e-book berhasil diperbarui.")


def aksi_hapus():
    if sesi["role"] != "admin":
        messagebox.showerror("Akses ditolak", "Hanya admin yang boleh menghapus e-book.")
        return

    id_book = kartu_terpilih["id"]
    if id_book is None:
        messagebox.showwarning("Peringatan", "Pilih dulu e-book yang ingin dihapus.")
        return

    buku = data_buku.get(id_book)
    nama = f'"{buku[1]}"' if buku else "ini"
    if not messagebox.askyesno("Konfirmasi", f"Yakin ingin menghapus e-book {nama}?"):
        return

    try:
        nama_file = ambil_file_pdf(id_book)
        hapus_book(id_book)
    except mysql.connector.Error as e:
        messagebox.showerror("Error Database", f"Gagal menghapus:\n{e}")
        return

    if nama_file:
        try:
            os.remove(os.path.join(PDF_DIR, nama_file))
        except OSError:
            pass
    muat_kategori()
    muat_koleksi()
    perbarui_statistik_beranda()


def buka_pdf():
    id_book = kartu_terpilih["id"]
    if id_book is None:
        messagebox.showwarning("Peringatan", "Pilih dulu e-book yang ingin dibuka.")
        return

    try:
        nama_file = ambil_file_pdf(id_book)
    except mysql.connector.Error as e:
        messagebox.showerror("Error Database", str(e))
        return

    if not nama_file:
        messagebox.showinfo("Info", "E-book ini belum memiliki file PDF.")
        return

    path = os.path.join(PDF_DIR, nama_file)
    if not os.path.exists(path):
        messagebox.showerror("File hilang", f"File tidak ditemukan:\n{path}")
        return

    os.startfile(path)


def tampil(nama):
    global halaman_aktif
    halaman_aktif = nama
    halaman[nama].tkraise()

    if nama == "Beranda":
        perbarui_statistik_beranda()
    elif nama == "Koleksi":
        atur_akses_koleksi()
        muat_kategori()
        muat_koleksi(entry_cari.get().strip())

    for n, b in tombol.items():
        b.config(
            bg=BIRU_UTAMA if n == nama else NAVY_GELAP,
            fg="white" if n == nama else "#cbd5e1",
        )


for nama in menu_list:
    b = tk.Button(
        navbar,
        text=nama,
        bg=NAVY_GELAP,
        fg="#cbd5e1",
        font=("Segoe UI", 10, "bold"),
        bd=0,
        padx=18,
        pady=14,
        activebackground=BIRU_HOVER,
        activeforeground="white",
        cursor="hand2",
        command=lambda n=nama: tampil(n),
    )
    b.pack(side="left", padx=2)

    b.bind(
        "<Enter>",
        lambda e, w=b, n=nama: w.config(
            bg=BIRU_UTAMA if n == halaman_aktif else NAVY_SEDANG, fg="white"
        ),
    )
    b.bind(
        "<Leave>",
        lambda e, w=b, n=nama: w.config(
            bg=BIRU_UTAMA if n == halaman_aktif else NAVY_GELAP,
            fg="white" if n == halaman_aktif else "#cbd5e1",
        ),
    )
    tombol[nama] = b

btn_cari.config(command=lambda: muat_koleksi(entry_cari.get().strip()))
btn_buka_pdf.config(command=buka_pdf)
btn_pilih_pdf.config(command=pilih_pdf)
btn_tambah_buku.config(command=aksi_tambah)
btn_update_buku.config(command=aksi_update)
btn_hapus_buku.config(command=aksi_hapus)
btn_mulai_baca.config(command=lambda: tampil("Koleksi"))
entry_cari.bind("<Return>", lambda e: muat_koleksi(entry_cari.get().strip()))


# =========================
# FUNGSI LOGIN / DAFTAR / LOGOUT
# =========================
def perbarui_info_user():
    nama = sesi["nama"] or "User"
    username = sesi["username"] or "-"
    role = (sesi["role"] or "user").upper()

    bagian_nama = nama.split()
    inisial = (
        "".join(kata[0].upper() for kata in bagian_nama[:2]) if bagian_nama else "?"
    )
    canvas_header.itemconfig(avatar_text_id, text=inisial)

    banner_beranda.itemconfig(sapaan_canvas_id, text=f"Selamat datang, {nama}!")
    lbl_nama_utama.config(text=nama)
    lbl_nama_val.config(text=nama)
    lbl_username_val.config(text=f"@{username}")

    if role == "ADMIN":
        lbl_role_badge.config(text=f"● {role}", bg="#fef2f2", fg=MERAH_HOVER)
    else:
        lbl_role_badge.config(text=f"● {role}", bg="#eff6ff", fg=BIRU_HOVER)


def proses_login():
    username = entry_user.get().strip()
    password = entry_pass.get()

    if not username or not password:
        messagebox.showwarning("Peringatan", "Username dan password wajib diisi!")
        return

    try:
        data = cek_login(username, password)
    except mysql.connector.Error as e:
        messagebox.showerror(
            "Error Database", f"Tidak bisa terhubung ke database:\n{e}"
        )
        return

    if data is None:
        messagebox.showerror("Login Gagal", "Username atau password salah!")
        return

    sesi.update(
        id=data["id"],
        username=data["username"],
        nama=data["nama_lengkap"],
        role=data["role"],
    )
    entry_user.delete(0, "end")
    entry_pass.delete(0, "end")
    perbarui_info_user()
    app_frame.tkraise()
    tampil("Beranda")


def proses_daftar():
    nama = reg_nama.get().strip()
    username = reg_user.get().strip()
    pw = reg_pass.get()
    pw2 = reg_pass2.get()

    if not (nama and username and pw and pw2):
        messagebox.showwarning("Peringatan", "Semua kolom wajib diisi!")
        return
    if " " in username:
        messagebox.showwarning("Peringatan", "Username tidak boleh mengandung spasi.")
        return
    if len(pw) < 6:
        messagebox.showwarning("Peringatan", "Password minimal 6 karakter.")
        return
    if pw != pw2:
        messagebox.showerror("Gagal", "Password dan ulangi password tidak sama.")
        return

    try:
        simpan_user(username, nama, pw)
    except mysql.connector.IntegrityError:
        messagebox.showerror("Gagal", "Username sudah dipakai. Pilih yang lain.")
        return
    except mysql.connector.Error as e:
        messagebox.showerror("Error Database", f"Gagal menyimpan akun:\n{e}")
        return

    messagebox.showinfo("Berhasil", "Akun berhasil dibuat. Silakan login.")
    for e in (reg_nama, reg_user, reg_pass, reg_pass2):
        e.delete(0, "end")
    login_frame.tkraise()


def logout():
    if messagebox.askyesno("Logout", "Yakin ingin keluar?"):
        sesi.update(id=None, username=None, nama=None, role=None)
        login_frame.tkraise()


# =========================
# HUBUNGKAN AKSI TOMBOL
# =========================
btn_login.config(command=proses_login)
btn_ke_daftar.config(command=lambda: daftar_frame.tkraise())
entry_pass.bind("<Return>", lambda e: proses_login())

btn_daftar.config(command=proses_daftar)
btn_ke_login.config(command=lambda: login_frame.tkraise())

# Area Tombol Aksi di bagian bawah kartu Account
area_aksi = tk.Frame(card_account, bg=BG_KARTU)
area_aksi.pack(fill="x", padx=32, pady=(14, 16))
area_aksi.columnconfigure((0, 1), weight=1)

btn_ganti_foto = tk.Button(
    area_aksi,
    text="Ganti Foto",
    font=("Segoe UI", 9, "bold"),
    pady=9,
    command=pilih_foto_baru,
)
gaya_tombol(btn_ganti_foto, "#e2e8f0", "#cbd5e1", fg=TEKS_GELAP)
btn_ganti_foto.grid(row=0, column=0, sticky="ew", padx=(0, 6))

btn_logout = tk.Button(
    area_aksi,
    text="Keluar dari Akun",
    font=("Segoe UI", 9, "bold"),
    pady=9,
    command=logout,
)
gaya_tombol(btn_logout, MERAH_UTAMA, MERAH_HOVER)
btn_logout.grid(row=0, column=1, sticky="ew", padx=(6, 0))

# =========================
# MULAI DARI FORM LOGIN
# =========================
login_frame.tkraise()
root.mainloop()
