import math
import os
import random
import shutil
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import fitz  # PyMuPDF untuk merender halaman PDF menjadi cover & pratinjau isi
from PIL import Image, ImageTk

from database import Database


PDF_DIR = "uploads_pdf"
COVER_DIR = "covers"


class EbookLibraryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("E-Book Library")
        self.root.geometry("1280x740")
        self.root.minsize(1024, 650)
        self.root.configure(bg="#eef2f6")

        os.makedirs(PDF_DIR, exist_ok=True)
        os.makedirs(COVER_DIR, exist_ok=True)
        self.db = Database("ebook_library.db")

        # State aplikasi
        self.current_user = None
        self.active_tab = "Beranda"
        self.selected_book_id = None
        self.selected_pdf_source = ""
        self.active_category = "Semua"
        self.cover_refs = []
        self.nav_buttons = {}
        self.login_anim_id = None

        # Container utama yang berganti antara Login & Aplikasi Utama
        self.root_container = tk.Frame(self.root, bg="#eef2f6")
        self.root_container.pack(fill="both", expand=True)

        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.show_login_page()

    def _on_mousewheel(self, event):
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def stop_login_animation(self):
        if self.login_anim_id is not None:
            try:
                self.root.after_cancel(self.login_anim_id)
            except Exception:
                pass
            self.login_anim_id = None

    def clear_root(self):
        self.stop_login_animation()
        for w in self.root_container.winfo_children():
            w.destroy()

    # ================= HALAMAN LOGIN & REGISTER BERANIMASI =================
    def show_login_page(self, register_mode=False):
        self.clear_root()
        self.current_user = None

        wrapper = tk.Frame(self.root_container, bg="#0f172a")
        wrapper.pack(fill="both", expand=True)

        # ---- PANEL KIRI: KANVAS VISUAL & ANIMASI ----
        hero_canvas = tk.Canvas(wrapper, bg="#0b1120", highlightthickness=0)
        hero_canvas.pack(side="left", fill="both", expand=True)

        # ---- PANEL KANAN: FORM LOGIN / REGISTER ----
        right_panel = tk.Frame(wrapper, bg="#f8fafc", width=500)
        right_panel.pack(side="right", fill="y")
        right_panel.pack_propagate(False)

        card = tk.Frame(
            right_panel, bg="white", padx=38, pady=34,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=410)

        badge = tk.Label(
            card,
            text="✨ REGISTRASI ANGGOTA" if register_mode else "🔐 PORTAL PERPUSTAKAAN DIGITAL",
            bg="#eff6ff", fg="#1d4ed8", font=("Segoe UI", 8, "bold"),
            padx=10, pady=4
        )
        badge.pack(anchor="w", pady=(0, 10))

        tk.Label(
            card,
            text="Buat Akun Baru" if register_mode else "Selamat Datang Kembali",
            bg="white", fg="#0f172a", font=("Segoe UI", 17, "bold")
        ).pack(anchor="w")

        tk.Label(
            card,
            text="Lengkapi data diri untuk mulai membaca e-book."
            if register_mode else "Masuk untuk mengakses koleksi e-book & PDF.",
            bg="white", fg="#64748b", font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(2, 18))

        nama_var = tk.StringVar()
        user_var = tk.StringVar()
        pass_var = tk.StringVar()
        show_pass = {"visible": False}

        def create_styled_input(parent, label_text, var, is_password=False):
            tk.Label(
                parent, text=label_text, bg="white", fg="#334155",
                font=("Segoe UI", 9, "bold")
            ).pack(anchor="w")

            box = tk.Frame(
                parent, bg="#f8fafc",
                highlightthickness=1, highlightbackground="#cbd5e1"
            )
            box.pack(fill="x", pady=(4, 12))

            entry = tk.Entry(
                box, textvariable=var, bg="#f8fafc", fg="#0f172a",
                font=("Segoe UI", 10), bd=0, relief="flat",
                show="•" if is_password else ""
            )
            entry.pack(side="left", fill="x", expand=True, padx=10, pady=8)

            def on_focus_in(_):
                box.config(bg="white", highlightbackground="#2563eb", highlightthickness=2)
                entry.config(bg="white")

            def on_focus_out(_):
                box.config(bg="#f8fafc", highlightbackground="#cbd5e1", highlightthickness=1)
                entry.config(bg="#f8fafc")

            entry.bind("<FocusIn>", on_focus_in)
            entry.bind("<FocusOut>", on_focus_out)

            if is_password:
                def toggle_pw():
                    show_pass["visible"] = not show_pass["visible"]
                    entry.config(show="" if show_pass["visible"] else "•")
                    eye_btn.config(text="Sembunyikan" if show_pass["visible"] else "Tampilkan")

                eye_btn = tk.Button(
                    box, text="Tampilkan", bg="#f8fafc", fg="#2563eb",
                    activebackground="#f8fafc", font=("Segoe UI", 8, "bold"),
                    bd=0, cursor="hand2", padx=8, command=toggle_pw
                )
                eye_btn.pack(side="right")

            return entry

        if register_mode:
            nama_entry = create_styled_input(card, "Nama Lengkap", nama_var)
            nama_entry.focus()

        user_entry = create_styled_input(card, "Username", user_var)
        if not register_mode:
            user_entry.focus()

        pass_entry = create_styled_input(card, "Password", pass_var, is_password=True)

        status_lbl = tk.Label(card, text="", bg="white", fg="#dc2626", font=("Segoe UI", 8, "bold"))
        status_lbl.pack(anchor="w", pady=(0, 6))

        def shake_card(step=0):
            if not card.winfo_exists():
                return
            offsets = [-10, 10, -8, 8, -5, 5, -2, 2, 0]
            if step < len(offsets):
                card.place_configure(relx=0.5, x=offsets[step])
                self.root.after(28, lambda: shake_card(step + 1))
            else:
                card.place_configure(relx=0.5, x=0)

        submit_btn = tk.Button(
            card,
            text="Daftar Sekarang" if register_mode else "Masuk ke Aplikasi →",
            bg="#2563eb", fg="white", activebackground="#1d4ed8", activeforeground="white",
            font=("Segoe UI", 10, "bold"), bd=0, pady=10, cursor="hand2"
        )
        submit_btn.pack(fill="x", pady=(2, 12))

        submit_btn.bind("<Enter>", lambda e: submit_btn.config(bg="#1d4ed8"))
        submit_btn.bind("<Leave>", lambda e: submit_btn.config(bg="#2563eb"))

        def handle_submit(event=None):
            u = user_var.get().strip()
            p = pass_var.get().strip()
            if register_mode:
                n = nama_var.get().strip()
                if not n or not u or not p:
                    status_lbl.config(text="⚠ Semua kolom wajib diisi.", fg="#dc2626")
                    shake_card()
                    return
                ok, msg = self.db.register_user(n, u, p, role="user")
                if ok:
                    messagebox.showinfo("Sukses", msg)
                    self.show_login_page(register_mode=False)
                else:
                    status_lbl.config(text=f"⚠ {msg}", fg="#dc2626")
                    shake_card()
            else:
                if not u or not p:
                    status_lbl.config(text="⚠ Masukkan username dan password terlebih dahulu.", fg="#dc2626")
                    shake_card()
                    return
                user_data = self.db.authenticate(u, p)
                if user_data:
                    status_lbl.config(text="✓ Login berhasil! Membuka koleksi...", fg="#16a34a")
                    submit_btn.config(text="Memuat Koleksi...", bg="#16a34a", state="disabled")
                    self.current_user = user_data
                    self.root.after(320, lambda: self.show_main_app(initial_tab="Koleksi"))
                else:
                    status_lbl.config(text="⚠ Username atau password tidak cocok.", fg="#dc2626")
                    shake_card()

        submit_btn.config(command=handle_submit)
        pass_entry.bind("<Return>", handle_submit)

        toggle_row = tk.Frame(card, bg="white")
        toggle_row.pack(fill="x")
        tk.Label(
            toggle_row,
            text="Sudah punya akun?" if register_mode else "Belum punya akun?",
            bg="white", fg="#64748b", font=("Segoe UI", 9)
        ).pack(side="left")

        tk.Button(
            toggle_row,
            text="Login di sini" if register_mode else "Daftar baru",
            bg="white", fg="#2563eb", activebackground="white",
            font=("Segoe UI", 9, "bold"), bd=0, cursor="hand2",
            command=lambda: self.show_login_page(register_mode=not register_mode)
        ).pack(side="left", padx=4)

        # ---- ANIMASI PARTIKEL, PULSE & TYPEWRITER DI KANVAS KIRI ----
        random.seed(42)
        orbs = []
        palette = ["#1d4ed8", "#2563eb", "#0284c7", "#4f46e5", "#0ea5e9"]
        for i in range(14):
            orbs.append({
                "x": random.uniform(40, 720),
                "y": random.uniform(40, 700),
                "r": random.uniform(18, 65),
                "speed_y": random.uniform(0.35, 0.9),
                "phase": random.uniform(0, math.tau),
                "color": palette[i % len(palette)],
            })

        floating_icons = [
            {"x_ratio": 0.20, "y_ratio": 0.22, "icon": "📘", "label": "Sains Data", "phase": 0.0},
            {"x_ratio": 0.80, "y_ratio": 0.26, "icon": "📙", "label": "Pemrograman", "phase": 1.6},
            {"x_ratio": 0.22, "y_ratio": 0.78, "icon": "📗", "label": "Self Improvement", "phase": 3.1},
            {"x_ratio": 0.78, "y_ratio": 0.75, "icon": "📕", "label": "Teknologi", "phase": 4.5},
        ]

        taglines = [
            "Baca e-book favoritmu kapan saja & di mana saja.",
            "Ekstrak sampul halaman pertama PDF secara otomatis.",
            "Intip cuplikan bab & isi halaman sebelum membaca penuh.",
        ]
        anim_state = {"tick": 0, "tag_idx": 0, "char_idx": 0, "pause": 0}

        def animate_hero():
            if not hero_canvas.winfo_exists():
                return
            try:
                w = hero_canvas.winfo_width()
                h = hero_canvas.winfo_height()
                if w < 50:
                    w, h = 780, 740

                hero_canvas.delete("all")
                t = anim_state["tick"] * 0.05

                step = 56
                for gx in range(0, w, step):
                    hero_canvas.create_line(gx, 0, gx, h, fill="#111c33")
                for gy in range(0, h, step):
                    hero_canvas.create_line(0, gy, w, gy, fill="#111c33")

                for orb in orbs:
                    orb["y"] -= orb["speed_y"]
                    if orb["y"] + orb["r"] < 0:
                        orb["y"] = h + orb["r"]
                        orb["x"] = random.uniform(40, max(120, w - 40))
                    ox = orb["x"] + math.sin(t + orb["phase"]) * 18
                    oy = orb["y"]
                    r = orb["r"]
                    hero_canvas.create_oval(
                        ox - r, oy - r, ox + r, oy + r,
                        outline=orb["color"], width=1.5, fill="#0f1d3a"
                    )

                cx, cy = w / 2, h / 2 - 20

                pulse = math.sin(t * 1.4) * 10
                for extra, col in [(74 + pulse, "#1e3a8a"), (54 + pulse * 0.6, "#2563eb")]:
                    hero_canvas.create_oval(
                        cx - extra, cy - 65 - extra, cx + extra, cy - 65 + extra,
                        outline=col, width=2
                    )

                hero_canvas.create_oval(
                    cx - 44, cy - 109, cx + 44, cy - 21,
                    fill="#1d4ed8", outline="#60a5fa", width=2
                )
                hero_canvas.create_text(
                    cx, cy - 65, text="📚", font=("Segoe UI Emoji", 30), fill="white"
                )

                hero_canvas.create_text(
                    cx, cy + 12, text="E-BOOK LIBRARY",
                    font=("Segoe UI", 24, "bold"), fill="white"
                )
                hero_canvas.create_text(
                    cx, cy + 42, text="Sistem Manajemen & Koleksi Buku Digital",
                    font=("Segoe UI", 11), fill="#93c5fd"
                )

                current_full = taglines[anim_state["tag_idx"]]
                if anim_state["pause"] > 0:
                    anim_state["pause"] -= 1
                    if anim_state["pause"] == 0:
                        anim_state["char_idx"] = 0
                        anim_state["tag_idx"] = (anim_state["tag_idx"] + 1) % len(taglines)
                else:
                    if anim_state["tick"] % 2 == 0:
                        anim_state["char_idx"] += 1
                        if anim_state["char_idx"] >= len(current_full):
                            anim_state["pause"] = 55

                shown_text = current_full[:anim_state["char_idx"]]
                cursor_char = "|" if (anim_state["tick"] // 10) % 2 == 0 else ""

                pill_w = min(460, w - 60)
                hero_canvas.create_rectangle(
                    cx - pill_w / 2, cy + 68, cx + pill_w / 2, cy + 104,
                    fill="#16223b", outline="#2563eb", width=1
                )
                hero_canvas.create_text(
                    cx, cy + 86, text=f"{shown_text}{cursor_char}",
                    font=("Segoe UI", 10), fill="#e2e8f0"
                )

                for item in floating_icons:
                    ix = w * item["x_ratio"]
                    iy = h * item["y_ratio"] + math.sin(t * 1.2 + item["phase"]) * 9
                    hero_canvas.create_rectangle(
                        ix - 64, iy - 22, ix + 64, iy + 22,
                        fill="#131f38", outline="#1e40af", width=1
                    )
                    hero_canvas.create_text(
                        ix, iy, text=f"{item['icon']} {item['label']}",
                        font=("Segoe UI", 9, "bold"), fill="#cbd5e1"
                    )

                anim_state["tick"] += 1
                self.login_anim_id = self.root.after(30, animate_hero)
            except tk.TclError:
                pass

        animate_hero()

    # ================= SHELL UTAMA & NAVBAR AKTIF =================
    def show_main_app(self, initial_tab="Koleksi"):
        self.clear_root()
        self.nav_buttons.clear()

        nav = tk.Frame(self.root_container, bg="#0f172a", height=48)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        tk.Label(
            nav, text="📚  E-BOOK", bg="#0f172a", fg="white",
            font=("Segoe UI", 12, "bold"), padx=20
        ).pack(side="left")

        for tab_name in ["Beranda", "Koleksi", "Account"]:
            btn = tk.Button(
                nav, text=tab_name, bg="#0f172a", fg="#cbd5e1",
                activebackground="#1e40af", activeforeground="white",
                bd=0, padx=18, pady=12, font=("Segoe UI", 10),
                cursor="hand2",
                command=lambda t=tab_name: self.switch_tab(t)
            )
            btn.pack(side="left")
            self.nav_buttons[tab_name] = btn

        tk.Button(
            nav, text="Logout", bg="#dc2626", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=5,
            cursor="hand2", command=self.show_login_page
        ).pack(side="right", padx=16)

        role_text = "ADMIN" if self.current_user["role"] == "admin" else "USER"
        tk.Label(
            nav,
            text=f"Halo, {self.current_user['nama']} ({role_text})",
            bg="#0f172a", fg="#e2e8f0", font=("Segoe UI", 9)
        ).pack(side="right", padx=8)

        self.page_container = tk.Frame(self.root_container, bg="#eef2f6")
        self.page_container.pack(fill="both", expand=True)

        self.switch_tab(initial_tab)

    def switch_tab(self, tab_name):
        self.active_tab = tab_name
        for name, btn in self.nav_buttons.items():
            if name == tab_name:
                btn.config(bg="#1d4ed8", fg="white", font=("Segoe UI", 10, "bold"))
            else:
                btn.config(bg="#0f172a", fg="#cbd5e1", font=("Segoe UI", 10, "normal"))

        for w in self.page_container.winfo_children():
            w.destroy()

        if tab_name == "Beranda":
            self.render_beranda_page()
        elif tab_name == "Koleksi":
            self.render_koleksi_page()
        elif tab_name == "Account":
            self.render_account_page()

    # ================= HALAMAN BERANDA =================
    def render_beranda_page(self):
        total_books, total_cats, total_pdfs = self.db.get_stats()

        hero = tk.Frame(self.page_container, bg="white", padx=28, pady=24, highlightthickness=1, highlightbackground="#e2e8f0")
        hero.pack(fill="x", padx=20, pady=20)

        tk.Label(
            hero,
            text=f"Selamat Datang, {self.current_user['nama']}!",
            bg="white", fg="#0f172a", font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")

        tk.Label(
            hero,
            text="Akses koleksi e-book digital, intip cuplikan bab menarik, dan baca PDF langsung di dalam aplikasi.",
            bg="white", fg="#475569", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(4, 16))

        tk.Button(
            hero, text="Buka Koleksi E-Book →", bg="#2563eb", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=8,
            cursor="hand2", command=lambda: self.switch_tab("Koleksi")
        ).pack(anchor="w")

        stats_row = tk.Frame(self.page_container, bg="#eef2f6")
        stats_row.pack(fill="x", padx=20)

        stat_items = [
            ("Total E-Book", str(total_books), "#1d4ed8"),
            ("Kategori Tersedia", str(total_cats), "#059669"),
            ("PDF Siap Baca", str(total_pdfs), "#d97706"),
        ]
        for title, val, color in stat_items:
            box = tk.Frame(stats_row, bg="white", padx=24, pady=18, width=240, highlightthickness=1, highlightbackground="#e2e8f0")
            box.pack(side="left", padx=(0, 14))
            tk.Label(box, text=title, bg="white", fg="#64748b", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(box, text=val, bg="white", fg=color, font=("Segoe UI", 22, "bold")).pack(anchor="w", pady=(4, 0))

    # ================= HALAMAN ACCOUNT =================
    def render_account_page(self):
        card = tk.Frame(self.page_container, bg="white", padx=30, pady=26, highlightthickness=1, highlightbackground="#e2e8f0")
        card.pack(anchor="nw", padx=20, pady=20)

        tk.Label(card, text="Informasi Akun", bg="white", fg="#0f172a", font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 14))

        details = [
            ("Nama Lengkap", self.current_user["nama"]),
            ("Username", self.current_user["username"]),
            ("Hak Akses (Role)", self.current_user["role"].upper()),
        ]
        for label, value in details:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", pady=5)
            tk.Label(row, text=f"{label}:", width=18, anchor="w", bg="white", fg="#64748b", font=("Segoe UI", 10)).pack(side="left")
            tk.Label(row, text=value, anchor="w", bg="white", fg="#0f172a", font=("Segoe UI", 10, "bold")).pack(side="left")

        tk.Button(
            card, text="Keluar dari Akun (Logout)", bg="#ef4444", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=16, pady=8,
            cursor="hand2", command=self.show_login_page
        ).pack(anchor="w", pady=(20, 0))

    # ================= HALAMAN KOLEKSI E-BOOK =================
    def render_koleksi_page(self):
        is_admin = (self.current_user["role"] == "admin")

        header = tk.Frame(self.page_container, bg="white", highlightthickness=1, highlightbackground="#e2e8f0")
        header.pack(fill="x", padx=12, pady=(10, 6))

        top_row = tk.Frame(header, bg="white")
        top_row.pack(fill="x", padx=16, pady=(12, 6))

        tk.Label(
            top_row, text="Koleksi E-book", bg="white", fg="#0f172a",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left")

        if is_admin:
            tk.Label(
                top_row, text="• MODE ADMIN", bg="#fee2e2", fg="#dc2626",
                font=("Segoe UI", 8, "bold"), padx=8, pady=3
            ).pack(side="left", padx=10)

        tk.Button(
            top_row, text="📖 Buka PDF", bg="#0f172a", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=5,
            cursor="hand2", command=self.open_selected_pdf
        ).pack(side="right", padx=(6, 0))

        tk.Button(
            top_row, text="👁 Lihat Isi Buku", bg="#2563eb", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=14, pady=5,
            cursor="hand2", command=self.open_ebook_preview
        ).pack(side="right", padx=(6, 0))

        tk.Button(
            top_row, text="Cari", bg="#e2e8f0", fg="#0f172a",
            font=("Segoe UI", 9, "bold"), bd=0, padx=14, pady=5,
            cursor="hand2", command=self.load_books
        ).pack(side="right", padx=(6, 0))

        self.search_var = tk.StringVar()
        search_entry = tk.Entry(
            top_row, textvariable=self.search_var, width=22,
            font=("Segoe UI", 10), relief="solid", bd=1
        )
        search_entry.pack(side="right", ipady=3)
        search_entry.bind("<Return>", lambda e: self.load_books())

        bottom_row = tk.Frame(header, bg="white")
        bottom_row.pack(fill="x", padx=16, pady=(2, 10))

        self.cat_filter_frame = tk.Frame(bottom_row, bg="white")
        self.cat_filter_frame.pack(side="left")

        self.count_label = tk.Label(
            bottom_row, text="0 e-book ditemukan • Klik 2x kartu untuk melihat isi dalam",
            bg="white", fg="#475569", font=("Segoe UI", 9, "bold")
        )
        self.count_label.pack(side="right")

        wrapper = tk.Frame(self.page_container, bg="#eef2f6")
        wrapper.pack(fill="both", expand=True, padx=12, pady=4)

        self.canvas = tk.Canvas(wrapper, bg="#eef2f6", highlightthickness=0)
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)

        self.cards_container = tk.Frame(self.canvas, bg="#eef2f6")
        self.cards_container.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        if is_admin:
            self.build_admin_panel()

        self.refresh_categories()
        self.load_books()

    def build_admin_panel(self):
        admin_wrapper = tk.Frame(self.page_container, bg="white", highlightthickness=1, highlightbackground="#cbd5e1")
        admin_wrapper.pack(fill="x", side="bottom")

        admin_header = tk.Frame(admin_wrapper, bg="#0f172a", height=28)
        admin_header.pack(fill="x")
        admin_header.pack_propagate(False)
        tk.Label(
            admin_header, text="⚙  PANEL KELOLA E-BOOK (KHUSUS ADMIN)",
            bg="#0f172a", fg="white", font=("Segoe UI", 8, "bold"), padx=14
        ).pack(side="left", pady=4)

        form = tk.Frame(admin_wrapper, bg="white", padx=16, pady=10)
        form.pack(fill="x")

        tk.Label(form, text="Judul Buku", bg="white", fg="#334155", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Penulis", bg="white", fg="#334155", font=("Segoe UI", 8, "bold")).grid(row=0, column=1, sticky="w", padx=8)
        tk.Label(form, text="Kategori", bg="white", fg="#334155", font=("Segoe UI", 8, "bold")).grid(row=0, column=2, sticky="w")
        tk.Label(form, text="Tahun", bg="white", fg="#334155", font=("Segoe UI", 8, "bold")).grid(row=0, column=3, sticky="w", padx=8)

        self.judul_var = tk.StringVar()
        self.penulis_var = tk.StringVar()
        self.kategori_var = tk.StringVar(value="self improvement")
        self.tahun_var = tk.StringVar()
        self.sinopsis_var = tk.StringVar()

        tk.Entry(form, textvariable=self.judul_var, width=26, font=("Segoe UI", 9), relief="solid", bd=1).grid(row=1, column=0, ipady=3)
        tk.Entry(form, textvariable=self.penulis_var, width=20, font=("Segoe UI", 9), relief="solid", bd=1).grid(row=1, column=1, padx=8, ipady=3)

        self.kategori_combo = ttk.Combobox(
            form, textvariable=self.kategori_var, width=18,
            values=["self improvement", "teknologi", "sains data", "pemrograman", "bisnis", "novel"]
        )
        self.kategori_combo.grid(row=1, column=2, ipady=2)

        tk.Entry(form, textvariable=self.tahun_var, width=8, font=("Segoe UI", 9), relief="solid", bd=1).grid(row=1, column=3, padx=8, ipady=3)

        tk.Button(
            form, text="+ Tambah Buku", bg="#16a34a", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, width=15, pady=5,
            cursor="hand2", command=self.add_book
        ).grid(row=1, column=4, padx=(6, 0))

        tk.Button(
            form, text="Reset Form", bg="#f1f5f9", fg="#334155",
            font=("Segoe UI", 8), bd=0, padx=10, pady=5,
            cursor="hand2", command=self.reset_form
        ).grid(row=1, column=5, padx=(8, 0))

        tk.Button(
            form, text="📎 Pilih PDF", bg="#e2e8f0", fg="#0f172a",
            font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=5,
            cursor="hand2", command=self.choose_pdf
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))

        self.pdf_status_label = tk.Label(
            form, text="Belum ada file PDF", bg="white", fg="#64748b", font=("Segoe UI", 8)
        )
        self.pdf_status_label.grid(row=2, column=1, sticky="w", padx=8, pady=(8, 0))

        teaser_box = tk.Frame(form, bg="white")
        teaser_box.grid(row=2, column=2, columnspan=2, sticky="w", pady=(8, 0))
        tk.Label(teaser_box, text="Cuplikan:", bg="white", fg="#334155", font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Entry(teaser_box, textvariable=self.sinopsis_var, width=24, font=("Segoe UI", 8), relief="solid", bd=1).pack(side="left", padx=(4, 0), ipady=2)

        tk.Button(
            form, text="🏷 Update Buku", bg="#2563eb", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, width=15, pady=5,
            cursor="hand2", command=self.update_book
        ).grid(row=2, column=4, padx=(6, 0), pady=(8, 0))

        tk.Button(
            form, text="🗑 Hapus Terpilih", bg="#ef4444", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, width=15, pady=5,
            cursor="hand2", command=self.delete_book
        ).grid(row=2, column=5, padx=(8, 0), pady=(8, 0))

    # ================= JENDELA OBJEK MENARIK & PRATINJAU ISI E-BOOK =================
    def open_ebook_preview(self):
        if not self.selected_book_id:
            messagebox.showinfo("Pilih Buku", "Klik salah satu kartu e-book terlebih dahulu untuk melihat isi dalamnya.")
            return

        detail = self.db.get_book_detail(self.selected_book_id)
        if not detail:
            return

        book_id, judul, penulis, kategori, tahun, pdf_path, cover_path, sinopsis, highlight = detail
        has_pdf = bool(pdf_path and os.path.exists(pdf_path))

        if not sinopsis or not sinopsis.strip():
            sinopsis = (
                f"“{judul}” karya {penulis} menghadirkan pembahasan terstruktur seputar {kategori}. "
                "Dilengkapi konsep inti, contoh penerapan nyata, serta rangkuman praktis yang mudah dipahami pembaca."
            )

        if highlight and highlight.strip():
            chapters = [h.strip() for h in highlight.split("|") if h.strip()]
        else:
            chapters = [
                f"Bab 1: Fondasi & Konsep Utama {kategori.title()}",
                f"Bab 2: Studi Kasus & Penerapan Praktis oleh {penulis}",
                "Bab 3: Intisari, Tips Eksekusi & Rangkuman Pembaca",
            ]

        pdf_doc = None
        total_pages = 3
        if has_pdf:
            try:
                pdf_doc = fitz.open(pdf_path)
                total_pages = max(1, len(pdf_doc))
            except Exception:
                pdf_doc = None

        est_minutes = max(5, total_pages * 2)

        win = tk.Toplevel(self.root)
        win.title(f"Intip Isi E-Book — {judul}")
        win.geometry("1120x690")
        win.minsize(960, 600)
        win.configure(bg="#eef2f6")
        win.transient(self.root)

        preview_state = {
            "page": 0,
            "zoom": 1.15,
            "photo_ref": None,
            "cover_ref": None,
            "anim_id": None,
            "tick": 0,
            "active_chapter": 0,
        }

        def on_close():
            if preview_state["anim_id"] is not None:
                try:
                    win.after_cancel(preview_state["anim_id"])
                except Exception:
                    pass
            if pdf_doc is not None:
                try:
                    pdf_doc.close()
                except Exception:
                    pass
            win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_close)

        # ---- 1. HEADER BANNER BERANIMASI ----
        banner = tk.Canvas(win, bg="#0f172a", height=74, highlightthickness=0)
        banner.pack(fill="x")

        sparkles = [
            {"rx": random.uniform(0.05, 0.95), "ry": random.uniform(0.15, 0.85), "phase": random.uniform(0, 6.28)}
            for _ in range(18)
        ]

        def animate_banner():
            if not banner.winfo_exists():
                return
            bw = banner.winfo_width() or 1120
            bh = 74
            banner.delete("all")
            t = preview_state["tick"] * 0.08

            for sp in sparkles:
                sx = bw * sp["rx"] + math.sin(t + sp["phase"]) * 8
                sy = bh * sp["ry"] + math.cos(t + sp["phase"]) * 4
                size = 2 + (math.sin(t * 1.5 + sp["phase"]) + 1) * 1.3
                banner.create_oval(sx - size, sy - size, sx + size, sy + size, fill="#38bdf8", outline="")

            banner.create_text(
                24, 26, anchor="w", text=f"✨ PRATINJAU ISI E-BOOK  •  {judul.upper()}",
                font=("Segoe UI", 13, "bold"), fill="white"
            )
            banner.create_text(
                24, 50, anchor="w",
                text=f"Penulis: {penulis}   |   Kategori: {kategori}   |   Tahun: {tahun}",
                font=("Segoe UI", 9), fill="#93c5fd"
            )
            preview_state["tick"] += 1
            preview_state["anim_id"] = win.after(45, animate_banner)

        animate_banner()

        # ---- 2. BODY SPLIT: KIRI (OBJEK MENARIK) & KANAN (HALAMAN BACA) ----
        body = tk.Frame(win, bg="#eef2f6")
        body.pack(fill="both", expand=True, padx=14, pady=12)

        left_panel = tk.Frame(body, bg="white", width=390, highlightthickness=1, highlightbackground="#cbd5e1")
        left_panel.pack(side="left", fill="y", padx=(0, 12))
        left_panel.pack_propagate(False)

        top_info = tk.Frame(left_panel, bg="white", padx=16, pady=14)
        top_info.pack(fill="x")

        shadow_frame = tk.Frame(top_info, bg="#cbd5e1", padx=3, pady=3)
        shadow_frame.pack(side="left")
        cover_holder = tk.Frame(shadow_frame, bg="#fce7f3", width=106, height=148)
        cover_holder.pack()
        cover_holder.pack_propagate(False)

        loaded_cover = False
        if cover_path and os.path.exists(cover_path):
            try:
                cimg = Image.open(cover_path).resize((106, 148), Image.Resampling.LANCZOS)
                cphoto = ImageTk.PhotoImage(cimg)
                preview_state["cover_ref"] = cphoto
                tk.Label(cover_holder, image=cphoto, bg="white", bd=0).pack(fill="both", expand=True)
                loaded_cover = True
            except Exception:
                loaded_cover = False

        if not loaded_cover:
            tk.Label(
                cover_holder, text=judul, bg="#fce7f3", fg="#831843",
                font=("Segoe UI", 8, "bold"), wraplength=90, justify="left", anchor="sw", padx=8, pady=8
            ).pack(fill="both", expand=True)

        meta_side = tk.Frame(top_info, bg="white", padx=12)
        meta_side.pack(side="left", fill="both", expand=True)

        tk.Label(
            meta_side, text="⭐ REKOMENDASI BACA", bg="#fef3c7", fg="#b45309",
            font=("Segoe UI", 7, "bold"), padx=7, pady=2
        ).pack(anchor="w")

        tk.Label(
            meta_side, text=judul, bg="white", fg="#0f172a",
            font=("Segoe UI", 11, "bold"), wraplength=215, justify="left"
        ).pack(anchor="w", pady=(5, 2))

        tk.Label(
            meta_side, text=f"oleh {penulis}", bg="white", fg="#64748b",
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(0, 8))

        stats_grid = tk.Frame(meta_side, bg="white")
        stats_grid.pack(fill="x")

        for st_lbl, st_val, st_bg, st_fg in [
            ("Halaman", f"{total_pages} Hal", "#eff6ff", "#1d4ed8"),
            ("Waktu Baca", f"±{est_minutes} Mnt", "#ecfdf5", "#047857"),
        ]:
            pill = tk.Frame(stats_grid, bg=st_bg, padx=8, pady=5)
            pill.pack(side="left", padx=(0, 6))
            tk.Label(pill, text=st_lbl, bg=st_bg, fg="#475569", font=("Segoe UI", 7)).pack(anchor="w")
            tk.Label(pill, text=st_val, bg=st_bg, fg=st_fg, font=("Segoe UI", 9, "bold")).pack(anchor="w")

        quote_box = tk.Frame(left_panel, bg="#f8fafc", padx=14, pady=10, highlightthickness=1, highlightbackground="#e2e8f0")
        quote_box.pack(fill="x", padx=16, pady=(2, 12))

        tk.Label(
            quote_box, text="💬 CUPLIKAN & DAYA TARIK ISI",
            bg="#f8fafc", fg="#1d4ed8", font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            quote_box, text=sinopsis, bg="#f8fafc", fg="#334155",
            font=("Segoe UI", 9, "italic"), wraplength=325, justify="left"
        ).pack(anchor="w")

        tk.Label(
            left_panel, text="📑 POIN & BAB MENARIK DI DALAMNYA",
            bg="white", fg="#0f172a", font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=16, pady=(0, 6))

        chapter_cards = []

        def select_chapter_card(idx):
            preview_state["active_chapter"] = idx
            for i, (frm, lbl) in enumerate(chapter_cards):
                if i == idx:
                    frm.config(bg="#eff6ff", highlightbackground="#2563eb", highlightthickness=2)
                    lbl.config(bg="#eff6ff", fg="#1d4ed8")
                else:
                    frm.config(bg="#f8fafc", highlightbackground="#e2e8f0", highlightthickness=1)
                    lbl.config(bg="#f8fafc", fg="#334155")
            if pdf_doc is None:
                preview_state["page"] = min(idx, total_pages - 1)
                render_preview_page()

        for idx, ch_text in enumerate(chapters[:3]):
            c_frame = tk.Frame(left_panel, bg="#f8fafc", padx=10, pady=8, highlightthickness=1, highlightbackground="#e2e8f0", cursor="hand2")
            c_frame.pack(fill="x", padx=16, pady=3)
            c_lbl = tk.Label(
                c_frame, text=f"✦  {ch_text}", bg="#f8fafc", fg="#334155",
                font=("Segoe UI", 8, "bold"), wraplength=325, justify="left", anchor="w"
            )
            c_lbl.pack(fill="x")
            chapter_cards.append((c_frame, c_lbl))
            c_frame.bind("<Button-1>", lambda e, i=idx: select_chapter_card(i))
            c_lbl.bind("<Button-1>", lambda e, i=idx: select_chapter_card(i))

        bottom_cta = tk.Frame(left_panel, bg="white", padx=16, pady=12)
        bottom_cta.pack(side="bottom", fill="x")

        if has_pdf:
            tk.Button(
                bottom_cta, text="📖 Buka PDF Layar Penuh", bg="#16a34a", fg="white",
                font=("Segoe UI", 9, "bold"), bd=0, pady=9, cursor="hand2",
                command=self.open_selected_pdf
            ).pack(fill="x")
        else:
            tk.Label(
                bottom_cta,
                text="ℹ File PDF lengkap belum diunggah oleh admin.\nMenampilkan cuplikan isi interaktif di panel kanan.",
                bg="#fefce8", fg="#854d0e", font=("Segoe UI", 8), padx=8, pady=6, justify="left"
            ).pack(fill="x")

        # PANEL KANAN: PRATINJAU HALAMAN ISI BUKU (PAGE FLIPPER)
        right_panel = tk.Frame(body, bg="white", highlightthickness=1, highlightbackground="#cbd5e1")
        right_panel.pack(side="left", fill="both", expand=True)

        toolbar = tk.Frame(right_panel, bg="#f8fafc", height=44, highlightthickness=1, highlightbackground="#e2e8f0")
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)

        page_indicator = tk.Label(
            toolbar, text=f"Halaman 1 dari {total_pages}",
            bg="#f8fafc", fg="#0f172a", font=("Segoe UI", 9, "bold"), padx=14
        )
        page_indicator.pack(side="left")

        def change_page(delta):
            new_p = preview_state["page"] + delta
            if 0 <= new_p < total_pages:
                preview_state["page"] = new_p
                render_preview_page()

        def change_zoom(delta):
            if pdf_doc is None:
                return
            preview_state["zoom"] = max(0.7, min(2.2, preview_state["zoom"] + delta))
            render_preview_page()

        tk.Button(
            toolbar, text="Berikutnya ▶", bg="#2563eb", fg="white",
            font=("Segoe UI", 8, "bold"), bd=0, padx=12, pady=5,
            cursor="hand2", command=lambda: change_page(1)
        ).pack(side="right", padx=(4, 12), pady=7)

        tk.Button(
            toolbar, text="◀ Sebelumnya", bg="#e2e8f0", fg="#0f172a",
            font=("Segoe UI", 8, "bold"), bd=0, padx=12, pady=5,
            cursor="hand2", command=lambda: change_page(-1)
        ).pack(side="right", padx=4, pady=7)

        if pdf_doc is not None:
            tk.Button(
                toolbar, text="Zoom +", bg="white", fg="#334155",
                font=("Segoe UI", 8, "bold"), bd=1, relief="solid", padx=8, pady=3,
                cursor="hand2", command=lambda: change_zoom(0.2)
            ).pack(side="right", padx=4, pady=7)

            tk.Button(
                toolbar, text="Zoom -", bg="white", fg="#334155",
                font=("Segoe UI", 8, "bold"), bd=1, relief="solid", padx=8, pady=3,
                cursor="hand2", command=lambda: change_zoom(-0.2)
            ).pack(side="right", padx=2, pady=7)

        page_canvas = tk.Canvas(right_panel, bg="#e2e8f0", highlightthickness=0)
        v_scroll = ttk.Scrollbar(right_panel, orient="vertical", command=page_canvas.yview)
        page_canvas.configure(yscrollcommand=v_scroll.set)
        v_scroll.pack(side="right", fill="y")
        page_canvas.pack(side="left", fill="both", expand=True)

        def render_preview_page():
            page_canvas.delete("all")
            p_idx = preview_state["page"]
            page_indicator.config(text=f"Halaman {p_idx + 1} dari {total_pages}")

            if pdf_doc is not None:
                page = pdf_doc.load_page(p_idx)
                pix = page.get_pixmap(matrix=fitz.Matrix(preview_state["zoom"], preview_state["zoom"]), alpha=False)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                photo = ImageTk.PhotoImage(img)
                preview_state["photo_ref"] = photo

                cw = max(page_canvas.winfo_width(), pix.width + 40)
                x_center = cw // 2
                page_canvas.create_rectangle(
                    x_center - pix.width // 2 + 4, 24,
                    x_center + pix.width // 2 + 4, 24 + pix.height,
                    fill="#94a3b8", outline=""
                )
                page_canvas.create_image(x_center, 20, anchor="n", image=photo)
                page_canvas.configure(scrollregion=(0, 0, cw, pix.height + 45))
            else:
                cw = page_canvas.winfo_width() or 680
                paper_w = min(560, cw - 50)
                x0 = (cw - paper_w) // 2
                y0 = 24
                paper_h = 470

                page_canvas.create_rectangle(x0 + 6, y0 + 6, x0 + paper_w + 6, y0 + paper_h + 6, fill="#cbd5e1", outline="")
                page_canvas.create_rectangle(x0, y0, x0 + paper_w, y0 + paper_h, fill="#fffbeb", outline="#fcd34d", width=2)

                page_canvas.create_rectangle(x0, y0, x0 + paper_w, y0 + 10, fill="#2563eb", outline="")
                active_ch = chapters[p_idx % len(chapters)]

                page_canvas.create_text(
                    x0 + 32, y0 + 42, anchor="w",
                    text=f"CUPLIKAN HALAMAN {p_idx + 1}  •  {kategori.upper()}",
                    font=("Segoe UI", 8, "bold"), fill="#2563eb"
                )
                page_canvas.create_text(
                    x0 + 32, y0 + 74, anchor="w", text=active_ch,
                    font=("Georgia", 14, "bold"), fill="#0f172a", width=paper_w - 64
                )
                page_canvas.create_line(x0 + 32, y0 + 112, x0 + paper_w - 32, y0 + 112, fill="#fde68a", width=2)

                sample_paragraphs = [
                    f"Dalam pembahasan ini, {penulis} mengajak pembaca menyelami inti dari “{judul}” secara runtut dan aplikatif.\n\n"
                    f"{sinopsis}\n\n"
                    "Setiap bagian disusun agar pembaca dapat langsung mempraktikkan gagasan utama ke dalam studi maupun aktivitas sehari-hari.",
                    f"Sorotan Utama pada {active_ch}:\n\n"
                    "1. Memahami pola pikir dasar sebelum melangkah ke tahap teknis.\n"
                    "2. Menghindari kesalahan umum yang sering dilakukan pemula.\n"
                    "3. Menerapkan langkah terukur untuk hasil yang konsisten.",
                    f"Ringkasan Penutup — {judul}:\n\n"
                    "Pembaca akan memperoleh kerangka berpikir yang jernih, contoh konkret, serta panduan langkah demi langkah yang siap diterapkan setelah menyelesaikan buku ini."
                ]

                page_canvas.create_text(
                    x0 + 32, y0 + 132, anchor="nw",
                    text=sample_paragraphs[p_idx % len(sample_paragraphs)],
                    font=("Georgia", 11), fill="#1e293b", width=paper_w - 64
                )

                page_canvas.create_text(
                    x0 + paper_w // 2, y0 + paper_h - 24,
                    text=f"— {p_idx + 1} —", font=("Georgia", 10, "italic"), fill="#92400e"
                )
                page_canvas.configure(scrollregion=(0, 0, cw, paper_h + 50))

        select_chapter_card(0)
        win.after(60, render_preview_page)

    # ================= EKSTRAK COVER & RENDER KARTU =================
    def process_pdf_and_cover(self, source_pdf_path, book_id):
        if not source_pdf_path or not os.path.exists(source_pdf_path):
            return "", ""

        dest_pdf = os.path.join(PDF_DIR, f"ebook_{book_id}.pdf")
        if os.path.abspath(source_pdf_path) != os.path.abspath(dest_pdf):
            shutil.copy2(source_pdf_path, dest_pdf)

        cover_path = os.path.join(COVER_DIR, f"cover_{book_id}.png")
        try:
            doc = fitz.open(dest_pdf)
            if len(doc) > 0:
                page = doc.load_page(0)
                pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                pix.save(cover_path)
            doc.close()
        except Exception as e:
            messagebox.showwarning("Peringatan Cover", f"PDF tersimpan, tetapi gagal merender cover:\n{e}")
            cover_path = ""

        return dest_pdf, cover_path

    def refresh_categories(self):
        for w in self.cat_filter_frame.winfo_children():
            w.destroy()

        tk.Label(
            self.cat_filter_frame, text="Kategori:", bg="white", fg="#475569",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(0, 8))

        # Pastikan pilihan 'Semua', 'novel', dan 'self improvement' selalu ada + kategori lain dari database
        db_cats = self.db.get_categories() if hasattr(self.db, "get_categories") else []
        ordered_cats = ["Semua", "novel", "self improvement"]
        for c in db_cats:
            if c and c not in ordered_cats:
                ordered_cats.append(c)

        cat_menu = tk.Menu(
            self.cat_filter_frame,
            tearoff=0,
            bg="white",
            fg="#0f172a",
            activebackground="#2563eb",
            activeforeground="white",
            font=("Segoe UI", 9),
            bd=1
        )
        for cat in ordered_cats:
            prefix = "✓  " if cat == self.active_category else "     "
            cat_menu.add_command(
                label=f"{prefix}{cat}",
                command=lambda c=cat: self.set_category_filter(c)
            )

        dropdown_btn = tk.Button(
            self.cat_filter_frame,
            text=f"{self.active_category}   ▼",
            bg="#1d4ed8",
            fg="white",
            activebackground="#1e40af",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            bd=0,
            padx=14,
            pady=4,
            cursor="hand2"
        )
        dropdown_btn.pack(side="left")

        def open_dropdown():
            x = dropdown_btn.winfo_rootx()
            y = dropdown_btn.winfo_rooty() + dropdown_btn.winfo_height() + 2
            try:
                cat_menu.tk_popup(x, y)
            finally:
                cat_menu.grab_release()

        dropdown_btn.config(command=open_dropdown)

    def set_category_filter(self, category):
        self.active_category = category
        self.refresh_categories()
        self.load_books()

    def load_books(self):
        for w in self.cards_container.winfo_children():
            w.destroy()
        self.cover_refs.clear()

        books = self.db.get_books(self.search_var.get(), self.active_category)
        self.count_label.config(text=f"{len(books)} e-book ditemukan • Klik 2x kartu untuk melihat isi dalam")

        max_cols = 6
        for idx, book in enumerate(books):
            self.create_book_card(book, idx // max_cols, idx % max_cols)

    def create_book_card(self, book, row, col):
        book_id, judul, penulis, kategori, tahun, pdf_path, cover_path = book
        is_selected = (book_id == self.selected_book_id)

        card_w = 182
        card = tk.Frame(
            self.cards_container,
            bg="white",
            width=card_w,
            height=308,
            highlightthickness=2 if is_selected else 1,
            highlightbackground="#2563eb" if is_selected else "#e2e8f0",
            cursor="hand2"
        )
        card.grid(row=row, column=col, padx=6, pady=6, sticky="nw")
        card.pack_propagate(False)

        cover_box = tk.Frame(card, bg="#fce7f3", width=card_w, height=192)
        cover_box.pack(fill="x")
        cover_box.pack_propagate(False)

        has_cover_img = False
        if cover_path and os.path.exists(cover_path):
            try:
                img = Image.open(cover_path)
                img = img.resize((card_w, 192), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.cover_refs.append(photo)
                cover_lbl = tk.Label(cover_box, image=photo, bg="white", bd=0)
                cover_lbl.pack(fill="both", expand=True)
                has_cover_img = True
            except Exception:
                has_cover_img = False

        if not has_cover_img:
            cover_lbl = tk.Label(
                cover_box, text=judul, bg="#fce7f3", fg="#831843",
                font=("Segoe UI", 9, "bold"), wraplength=155, justify="left",
                anchor="sw", padx=12, pady=12
            )
            cover_lbl.pack(fill="both", expand=True)

        peek_badge = tk.Label(
            cover_box, text="✨ Intip Isi", bg="#0f172a", fg="white",
            font=("Segoe UI", 7, "bold"), padx=6, pady=2
        )
        peek_badge.place(relx=0.95, rely=0.05, anchor="ne")

        info = tk.Frame(card, bg="white", padx=10, pady=8)
        info.pack(fill="both", expand=True)

        title_lbl = tk.Label(
            info, text=judul, bg="white", fg="#0f172a",
            font=("Segoe UI", 9, "bold"), anchor="w", justify="left"
        )
        title_lbl.pack(fill="x")

        author_lbl = tk.Label(
            info, text=penulis, bg="white", fg="#64748b",
            font=("Segoe UI", 8), anchor="w"
        )
        author_lbl.pack(fill="x", pady=(1, 4))

        meta_row = tk.Frame(info, bg="white")
        meta_row.pack(fill="x")

        cat_pill = tk.Label(
            meta_row, text=kategori[:15], bg="#eff6ff", fg="#2563eb",
            font=("Segoe UI", 7, "bold"), padx=6, pady=1
        )
        cat_pill.pack(side="left")

        year_lbl = tk.Label(
            meta_row, text=tahun, bg="white", fg="#64748b",
            font=("Segoe UI", 8)
        )
        year_lbl.pack(side="right")

        has_pdf = bool(pdf_path and os.path.exists(pdf_path))
        status_lbl = tk.Label(
            info,
            text="• PDF Tersedia" if has_pdf else "• Pratinjau Cuplikan",
            bg="white",
            fg="#16a34a" if has_pdf else "#2563eb",
            font=("Segoe UI", 8, "bold"),
            anchor="w"
        )
        status_lbl.pack(fill="x", pady=(5, 0))

        for widget in [card, cover_box, cover_lbl, peek_badge, info, title_lbl, author_lbl, meta_row, cat_pill, year_lbl, status_lbl]:
            widget.bind("<Button-1>", lambda e, b=book: self.select_book(b))
            widget.bind("<Double-Button-1>", lambda e, b=book: self.select_and_preview(b))

    # ================= AKSI CRUD & BUKA PDF =================
    def choose_pdf(self):
        file_path = filedialog.askopenfilename(
            title="Pilih File E-Book PDF",
            filetypes=[("File PDF", "*.pdf")]
        )
        if file_path:
            self.selected_pdf_source = file_path
            filename = os.path.basename(file_path)
            self.pdf_status_label.config(text=f"Dipilih: {filename}", fg="#16a34a")
            if not self.judul_var.get().strip():
                self.judul_var.set(os.path.splitext(filename)[0])

    def add_book(self):
        judul = self.judul_var.get().strip()
        penulis = self.penulis_var.get().strip() or "Anonim"
        kategori = self.kategori_var.get().strip() or "Umum"
        tahun = self.tahun_var.get().strip() or "2026"
        sinopsis = self.sinopsis_var.get().strip()

        if not judul:
            messagebox.showwarning("Input Kosong", "Masukkan Judul Buku terlebih dahulu.")
            return

        new_id = self.db.add_book(judul, penulis, kategori, tahun, sinopsis=sinopsis)
        pdf_path, cover_path = self.process_pdf_and_cover(self.selected_pdf_source, new_id)
        self.db.update_book_files(new_id, pdf_path, cover_path)

        self.reset_form()
        self.refresh_categories()
        self.load_books()

    def select_book(self, book):
        book_id, judul, penulis, kategori, tahun, pdf_path, cover_path = book
        self.selected_book_id = book_id
        self.selected_pdf_source = ""

        if self.current_user["role"] == "admin":
            self.judul_var.set(judul)
            self.penulis_var.set(penulis)
            self.kategori_var.set(kategori)
            self.tahun_var.set(tahun)

            detail = self.db.get_book_detail(book_id)
            if detail and len(detail) > 7:
                self.sinopsis_var.set(detail[7] or "")

            if pdf_path and os.path.exists(pdf_path):
                self.pdf_status_label.config(text=f"Tersimpan: {os.path.basename(pdf_path)}", fg="#2563eb")
            else:
                self.pdf_status_label.config(text="Belum ada file PDF", fg="#64748b")

        self.load_books()

    def select_and_preview(self, book):
        self.select_book(book)
        self.open_ebook_preview()

    def update_book(self):
        if not self.selected_book_id:
            messagebox.showinfo("Pilih Buku", "Klik salah satu kartu e-book terlebih dahulu untuk diperbarui.")
            return

        judul = self.judul_var.get().strip()
        penulis = self.penulis_var.get().strip()
        kategori = self.kategori_var.get().strip()
        tahun = self.tahun_var.get().strip()
        sinopsis = self.sinopsis_var.get().strip()

        if not judul:
            messagebox.showwarning("Input Kosong", "Judul buku tidak boleh kosong.")
            return

        self.db.update_book(self.selected_book_id, judul, penulis, kategori, tahun, sinopsis=sinopsis)
        if self.selected_pdf_source:
            pdf_path, cover_path = self.process_pdf_and_cover(self.selected_pdf_source, self.selected_book_id)
            self.db.update_book_files(self.selected_book_id, pdf_path, cover_path)

        self.reset_form()
        self.refresh_categories()
        self.load_books()

    def delete_book(self):
        if not self.selected_book_id:
            messagebox.showinfo("Pilih Buku", "Klik kartu e-book yang ingin dihapus terlebih dahulu.")
            return

        if not messagebox.askyesno("Konfirmasi Hapus", "Yakin ingin menghapus e-book terpilih?"):
            return

        files = self.db.delete_book(self.selected_book_id)
        for path in files:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

        self.reset_form()
        self.refresh_categories()
        self.load_books()

    def open_selected_pdf(self):
        if not self.selected_book_id:
            messagebox.showinfo("Pilih Buku", "Klik salah satu kartu e-book terlebih dahulu.")
            return

        pdf_path = self.db.get_pdf_path(self.selected_book_id)
        if not pdf_path or not os.path.exists(pdf_path):
            messagebox.showwarning("PDF Tidak Ada", "E-book ini belum memiliki file PDF yang diunggah.")
            return

        if sys.platform.startswith("win"):
            os.startfile(os.path.abspath(pdf_path))
        elif sys.platform == "darwin":
            subprocess.run(["open", pdf_path])
        else:
            subprocess.run(["xdg-open", pdf_path])

    def reset_form(self):
        self.selected_book_id = None
        self.selected_pdf_source = ""
        if self.current_user and self.current_user["role"] == "admin":
            self.judul_var.set("")
            self.penulis_var.set("")
            self.kategori_var.set("self improvement")
            self.tahun_var.set("")
            self.sinopsis_var.set("")
            self.pdf_status_label.config(text="Belum ada file PDF", fg="#64748b")


if __name__ == "__main__":
    root = tk.Tk()
    app = EbookLibraryApp(root)
    root.mainloop()