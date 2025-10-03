import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import customtkinter as ctk

import json
import os
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from cryptography.exceptions import InvalidTag


DATA_FILE = "accounts_secure.bin"
NONCE_SIZE = 12
KEY_SIZE = 32

class EmailAppManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Email App Usage Manager v1.2")
        self.root.configure(bg="#1e1e1e")
        self.root.resizable(True, True)
        self.root.geometry("700x400")



        # Data
        self.accounts = []
        self.app_columns = []
        self.password_hidden = True
        self.enc_key = None

        # Password login
        self.prompt_password_and_load()
        # Jika login gagal, root sudah destroy, return agar tidak lanjut inisialisasi widget
        if not self.enc_key:
            return
        # Fokus dan on top setelah login
        self.root.after(100, self.bring_to_front)
    def password_popup(self, title, prompt1, prompt2=None, confirm=False):
        result = {}
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg="#222")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        win.geometry(f"300x{'140' if confirm else '100'}")
        win.update_idletasks()
        # Center
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 150
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (70 if not confirm else 90)
        win.geometry(f"+{x}+{y}")

        tk.Label(win, text=prompt1, bg="#222", fg="white").pack(pady=(12,2))
        entry1 = tk.Entry(win, show="*", width=28, bg="#333", fg="white", insertbackground="white")
        entry1.pack(pady=(0,8))
        # Fokus window dan entry1 setelah window benar-benar muncul
        win.after(50, lambda: (win.focus_force(), entry1.focus_set()))
        if confirm:
            tk.Label(win, text=prompt2, bg="#222", fg="white").pack()
            entry2 = tk.Entry(win, show="*", width=28, bg="#333", fg="white", insertbackground="white")
            entry2.pack(pady=(0,8))
        else:
            entry2 = None

        def submit(event=None):
            v1 = entry1.get()
            v2 = entry2.get() if entry2 else None
            if not v1 or (confirm and not v2):
                return
            result['val1'] = v1
            if confirm:
                result['val2'] = v2
            win.destroy()

        entry1.bind('<Return>', submit)
        if entry2:
            entry2.bind('<Return>', submit)
        btn = tk.Button(win, text="OK", command=submit, bg="#4CAF50", fg="white", width=10)
        btn.pack(pady=(0,8))
        win.wait_window()
        if not result:
            return None if not confirm else (None, None)
        return result['val1'] if not confirm else (result['val1'], result['val2'])
    def show_info_popup(self):
        info = (
            "INFORMASI PENGGUNAAN\n"
            "-----------------------------\n"
            "• Tambah Email: Isi email & password, klik 'Add Email'. Username tanpa @ akan otomatis jadi @gmail.com.\n"
            "• Navigasi kolom Email/Password: Gunakan tombol atas/bawah dan enter pada keyboard.\n"
            "• Tambah App: Klik 'Add App' untuk menambah kolom aplikasi baru.\n"
            "• Copy Email/Password: Pilih baris, klik 'Copy Email', 'Copy Password', atau 'Copy All'.\n"
            "   - Copy All: Email & password dicopy sekaligus, tinggal Ctrl+V untuk paste keduanya.\n"
            "• Tampilkan/Sembunyikan Password: Klik 'Show Passwords'.\n"
            "• Hapus Baris: Pilih baris, klik 'Delete Selected Row'.\n"
            "• Hapus Kolom App: Klik kanan pada header kolom app, pilih 'Delete'.\n"
            "• Toggle Status App: Klik pada sel kolom app untuk centang/uncentang.\n"
            "• Scroll otomatis aktif jika kolom aplikasi banyak.\n\n"
            "Keamanan & Reset:\n"
            "- Data terenkripsi, login wajib password.\n"
            "- Lupa password? Hapus kedua file: accounts_apps.json & accounts_salt.bin (data lama hilang, aplikasi minta password baru).\n"
            "- Backup kedua file tersebut jika ingin pindah data.\n\n"
            "Developer: antonimous\nEmail: antonriyawan511@gmail.com"
        )
        messagebox.showinfo("Info Penggunaan", info)

    # (duplikasi __init__ dihapus, sudah digabung di atas)

    def bring_to_front(self):
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after(500, lambda: self.root.attributes('-topmost', False))


        # Input frame
        frame_input = tk.Frame(self.root, bg="#1e1e1e")
        frame_input.pack(pady=10)

        tk.Label(frame_input, text="Email:", fg="white", bg="#1e1e1e").grid(row=0, column=0)
        self.entry_email = ctk.CTkEntry(frame_input, width=180, height=32, corner_radius=16, fg_color="#2d2d2d", text_color="white", border_color="#444", border_width=1)
        self.entry_email.grid(row=0, column=1, padx=4, pady=4)

        tk.Label(frame_input, text="Password:", fg="white", bg="#1e1e1e").grid(row=1, column=0)
        self.entry_password = ctk.CTkEntry(frame_input, width=180, height=32, corner_radius=16, fg_color="#2d2d2d", text_color="white", border_color="#444", border_width=1, show="*")
        self.entry_password.grid(row=1, column=1, padx=4, pady=4)

        tk.Button(frame_input, text="Add Email", command=self.add_account, bg="#4CAF50", fg="white").grid(row=0, column=2, rowspan=2, padx=5)
        tk.Button(frame_input, text="Add App", command=self.add_app_dialog, bg="#2196F3", fg="white").grid(row=0, column=3, rowspan=2, padx=5)

        # Keyboard bindings
        self.entry_email.bind("<Down>", lambda e: self.entry_password.focus_set())
        self.entry_email.bind("<Return>", self.add_account)
        self.entry_password.bind("<Return>", self.add_account)
        self.entry_password.bind("<Up>", lambda e: self.entry_email.focus_set())

        tk.Button(frame_input, text="Add Email", command=self.add_account, bg="#4CAF50", fg="white").grid(row=0, column=2, rowspan=2, padx=5)
        tk.Button(frame_input, text="Add App", command=self.add_app_dialog, bg="#2196F3", fg="white").grid(row=0, column=3, rowspan=2, padx=5)

        # Keyboard bindings
        self.entry_email.bind("<Down>", lambda e: self.entry_password.focus_set())
        self.entry_email.bind("<Return>", lambda e: self.add_account())
        self.entry_password.bind("<Return>", lambda e: self.add_account())
        self.entry_password.bind("<Up>", lambda e: self.entry_email.focus_set())

        # Treeview dengan scrollbar horizontal
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2d2d2d", foreground="white", fieldbackground="#2d2d2d", rowheight=25)
        style.map("Treeview", background=[("selected", "#0078D7")])
        style.configure("Treeview.Heading", background="#1e1e1e", foreground="white")

        # Frame untuk Treeview dan scrollbar
        self.tree_frame = tk.Frame(root)
        self.tree_frame.pack(pady=10, fill="both", expand=True)

        # Scrollbar horizontal
        self.h_scroll = ttk.Scrollbar(self.tree_frame, orient="horizontal")
        self.h_scroll.pack(side="bottom", fill="x")

        # Treeview
        self.tree = ttk.Treeview(self.tree_frame, show="headings", xscrollcommand=self.h_scroll.set)
        self.tree.pack(side="top", fill="both", expand=True)
        self.h_scroll.config(command=self.tree.xview)

        # Bind click left for toggle, right click for delete column
        self.tree.bind("<Button-1>", self.on_cell_click)
        self.tree.bind("<Button-3>", self.on_right_click_column)

        # Buttons frame
        frame_buttons = tk.Frame(root, bg="#1e1e1e")
        frame_buttons.pack(pady=5)

        tk.Button(frame_buttons, text="Copy Email", command=self.copy_email, bg="#9C27B0", fg="white").grid(row=0, column=0, padx=5)
        tk.Button(frame_buttons, text="Copy Password", command=self.copy_password, bg="#FF9800", fg="white").grid(row=0, column=1, padx=5)
        tk.Button(frame_buttons, text="Copy All", command=self.copy_all, bg="#3F51B5", fg="white").grid(row=0, column=2, padx=5)
        tk.Button(frame_buttons, text="Delete Selected Row", command=self.delete_row, bg="#f44336", fg="white").grid(row=0, column=3, padx=5)
        self.btn_toggle_pass = tk.Button(frame_buttons, text="Show Passwords", command=self.toggle_password_view, bg="#607D8B", fg="white")
        self.btn_toggle_pass.grid(row=0, column=4, padx=5)
        # Tombol Info
        btn_info = tk.Button(frame_buttons, text="Info", command=self.show_info_popup, bg="#00BCD4", fg="white")
        btn_info.grid(row=0, column=5, padx=5)

        # Setup columns once
        self.setup_tree_columns()
        self.refresh_tree()
    # --- ENCRYPTION UTILS ---
    def derive_key(self, password, salt):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=KEY_SIZE,
            salt=salt,
            iterations=100_000,
            backend=default_backend()
        )
        return kdf.derive(password.encode())

    def encrypt_data(self, data, key):
        from os import urandom
        nonce = urandom(NONCE_SIZE)
        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce), backend=default_backend())
        encryptor = cipher.encryptor()
        ct = encryptor.update(data) + encryptor.finalize()
        return nonce + encryptor.tag + ct

    def decrypt_data(self, enc_data, key):
        nonce = enc_data[:NONCE_SIZE]
        tag = enc_data[NONCE_SIZE:NONCE_SIZE+16]
        ct = enc_data[NONCE_SIZE+16:]
        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce, tag), backend=default_backend())
        decryptor = cipher.decryptor()
        return decryptor.update(ct) + decryptor.finalize()

    def get_salt(self):
        # Salt disimpan di awal file DATA_FILE (16 byte pertama) atau di self.salt jika setup baru
        if hasattr(self, 'salt') and self.salt is not None:
            return self.salt
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "rb") as f:
                salt = f.read(16)
                if len(salt) == 16:
                    self.salt = salt
                    return salt
        # Jika belum ada file, generate salt baru
        self.salt = os.urandom(16)
        return self.salt

    def prompt_password_and_load(self):
        # Jika file belum ada, setup password pertama kali
        if not os.path.exists(DATA_FILE):
            while True:
                pwd1, pwd2 = self.password_popup("Buat Password", "Buat password aplikasi:", "Ulangi password:", confirm=True)
                if pwd1 is None or pwd1.strip() == "":
                    messagebox.showerror("Error", "Password tidak boleh kosong!")
                    continue
                if pwd2 != pwd1:
                    messagebox.showerror("Error", "Password tidak cocok!")
                    continue
                break
            self.salt = os.urandom(16)
            key = self.derive_key(pwd1, self.salt)
            self.accounts = []
            self.app_columns = []
            self.enc_key = key
            self.save_data()  # simpan file kosong terenkripsi
            return
        # Jika sudah ada file, login biasa
        for _ in range(3):
            pwd = self.password_popup("Login", "Masukkan password aplikasi:")
            if pwd is None:
                self.root.destroy()
                return
            salt = self.get_salt()
            key = self.derive_key(pwd, salt)
            try:
                self.load_data(key)
                self.enc_key = key
                return
            except Exception:
                messagebox.showerror("Error", "Password salah atau file rusak!")
        self.root.destroy()
        return

        # Input frame
        frame_input = tk.Frame(root, bg="#1e1e1e")
        frame_input.pack(pady=10)

        tk.Label(frame_input, text="Email:", fg="white", bg="#1e1e1e").grid(row=0, column=0)
        self.entry_email = tk.Entry(frame_input, bg="#2d2d2d", fg="white", insertbackground="white")
        self.entry_email.grid(row=0, column=1)

        tk.Label(frame_input, text="Password:", fg="white", bg="#1e1e1e").grid(row=1, column=0)
        self.entry_password = tk.Entry(frame_input, bg="#2d2d2d", fg="white", insertbackground="white")
        self.entry_password.grid(row=1, column=1)

        tk.Button(frame_input, text="Add Email", command=self.add_account, bg="#4CAF50", fg="white").grid(row=0, column=2, rowspan=2, padx=5)
        tk.Button(frame_input, text="Add App", command=self.add_app_dialog, bg="#2196F3", fg="white").grid(row=0, column=3, rowspan=2, padx=5)

        # Keyboard bindings
        self.entry_email.bind("<Down>", lambda e: self.entry_password.focus_set())
        self.entry_email.bind("<Return>", lambda e: self.add_account())
        self.entry_password.bind("<Return>", lambda e: self.add_account())
        self.entry_password.bind("<Up>", lambda e: self.entry_email.focus_set())



        # Treeview dengan scrollbar horizontal
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2d2d2d", foreground="white", fieldbackground="#2d2d2d", rowheight=25)
        style.map("Treeview", background=[("selected", "#0078D7")])
        style.configure("Treeview.Heading", background="#1e1e1e", foreground="white")

        # Frame untuk Treeview dan scrollbar
        self.tree_frame = tk.Frame(root)
        self.tree_frame.pack(pady=10, fill="both", expand=True)

        # Scrollbar horizontal
        self.h_scroll = ttk.Scrollbar(self.tree_frame, orient="horizontal")
        self.h_scroll.pack(side="bottom", fill="x")

        # Treeview
        self.tree = ttk.Treeview(self.tree_frame, show="headings", xscrollcommand=self.h_scroll.set)
        self.tree.pack(side="top", fill="both", expand=True)
        self.h_scroll.config(command=self.tree.xview)

        # Bind click left for toggle, right click for delete column
        self.tree.bind("<Button-1>", self.on_cell_click)
        self.tree.bind("<Button-3>", self.on_right_click_column)

        # Buttons frame
        frame_buttons = tk.Frame(root, bg="#1e1e1e")
        frame_buttons.pack(pady=5)

        tk.Button(frame_buttons, text="Copy Email", command=self.copy_email, bg="#9C27B0", fg="white").grid(row=0, column=0, padx=5)
        tk.Button(frame_buttons, text="Copy Password", command=self.copy_password, bg="#FF9800", fg="white").grid(row=0, column=1, padx=5)
        tk.Button(frame_buttons, text="Copy All", command=self.copy_all, bg="#3F51B5", fg="white").grid(row=0, column=2, padx=5)
        tk.Button(frame_buttons, text="Delete Selected Row", command=self.delete_row, bg="#f44336", fg="white").grid(row=0, column=3, padx=5)
        self.btn_toggle_pass = tk.Button(frame_buttons, text="Show Passwords", command=self.toggle_password_view, bg="#607D8B", fg="white")
        self.btn_toggle_pass.grid(row=0, column=4, padx=5)

        # Setup columns once
        self.setup_tree_columns()
        self.refresh_tree()

    # ---------------- Data load/save ----------------
    def load_data(self, key=None):
        if not os.path.exists(DATA_FILE):
            self.accounts = []
            self.app_columns = []
            return
        with open(DATA_FILE, "rb") as f:
            salt = f.read(16)
            enc = f.read()
        if key is None:
            raise Exception("Key required")
        try:
            dec = self.decrypt_data(enc, key)
            data = json.loads(dec.decode())
            self.accounts = data.get("accounts", [])
            self.app_columns = data.get("apps", [])
        except InvalidTag:
            raise Exception("Invalid password or file")

    def save_data(self):
        if not self.enc_key:
            return
        data = {"accounts": self.accounts, "apps": self.app_columns}
        raw = json.dumps(data, indent=2).encode()
        enc = self.encrypt_data(raw, self.enc_key)
        salt = self.get_salt()
        with open(DATA_FILE, "wb") as f:
            f.write(salt + enc)

    # ---------------- Add Email / App ----------------
    def add_account(self, event=None):
        email = self.entry_email.get().strip()
        password = self.entry_password.get().strip()
        if not email or not password:
            pass
            return
        if "@" not in email:
            email += "@gmail.com"

        # Cek duplikasi email
        if any(acc["email"] == email for acc in self.accounts):
            pass
            return

        apps_status = {app: False for app in self.app_columns}
        self.accounts.append({"email": email, "password": password, "apps": apps_status})
        self.save_data()
        self.entry_email.delete(0, tk.END)
        self.entry_password.delete(0, tk.END)
        self.entry_email.focus_set()
        self.refresh_tree()


    def add_app_dialog(self):
        app_name = simpledialog.askstring("Add App", "Enter App name:")
        if not app_name or app_name in self.app_columns:
            return
        self.app_columns.append(app_name)
        for acc in self.accounts:
            acc["apps"][app_name] = False
        self.save_data()
        self.setup_tree_columns()
        self.refresh_tree()

    # ---------------- Treeview ----------------
    def setup_tree_columns(self):
        self.tree["columns"] = ["Email", "Password"] + self.app_columns
        # Hitung lebar kolom Email berdasarkan email terpanjang
        max_email_len = max([len(acc["email"]) for acc in self.accounts], default=10)
        email_width = max(40, max_email_len * 8)
        min_width = 600
        max_width = 1200
        # Hitung total lebar kolom default
        col_widths = []
        for col in self.tree["columns"]:
            if col == "Email":
                col_widths.append(email_width)
            elif col == "Password":
                col_widths.append(120)
            else:
                col_widths.append(max(80, len(col)*12))
        total_width = sum(col_widths)
        # Jika total kolom < window, stretch kolom agar simetris
        win_width = min(max(total_width + 20, min_width), max_width)
        if total_width < win_width:
            # Bagi sisa lebar ke semua kolom secara proporsional
            extra = win_width - total_width
            per_col = extra // len(col_widths)
            col_widths = [w + per_col for w in col_widths]
            # Jika ada sisa, tambahkan ke kolom terakhir
            if extra % len(col_widths):
                col_widths[-1] += extra % len(col_widths)
            stretch_flags = [True] * len(col_widths)
        else:
            stretch_flags = [False] * len(col_widths)
        # Set kolom
        for idx, col in enumerate(self.tree["columns"]):
            if col == "Email":
                anchor = "w"
            elif col == "Password":
                anchor = "center"
            else:
                anchor = "center"
            self.tree.heading(col, text=col)
            self.tree.column(col, width=col_widths[idx], anchor=anchor, stretch=stretch_flags[idx])
        self.root.geometry(f"{win_width}x600")

    def refresh_tree(self):
        # Clear rows
        self.tree.delete(*self.tree.get_children())

        for acc in self.accounts:
            row_values = [acc["email"], "********" if self.password_hidden else acc["password"]]
            for app in self.app_columns:
                status = acc["apps"].get(app, False)
                row_values.append("☑" if status else "☐")
            self.tree.insert("", tk.END, values=row_values)

    # ---------------- Toggle App Status ----------------
    def on_cell_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        col = self.tree.identify_column(event.x)
        row = self.tree.identify_row(event.y)
        if not row or not col:
            return
        col_index = int(col.replace("#", "")) - 1
        if col_index < 2:  # Email/Password
            return
        acc_index = self.tree.index(row)
        app_name = self.app_columns[col_index - 2]
        self.accounts[acc_index]["apps"][app_name] = not self.accounts[acc_index]["apps"][app_name]
        self.save_data()
        # Update only this cell
        new_value = "☑" if self.accounts[acc_index]["apps"][app_name] else "☐"
        current_values = list(self.tree.item(row, "values"))
        current_values[col_index] = new_value
        self.tree.item(row, values=current_values)

    # ---------------- Delete App Column via Right Click ----------------
    def on_right_click_column(self, event):
        col = self.tree.identify_column(event.x)
        col_index = int(col.replace("#","")) - 1
        if col_index < 2:  # Email/Password
            return
        app_name = self.app_columns[col_index - 2]
        if messagebox.askyesno("Delete App", f"Delete entire column '{app_name}'?"):
            self.app_columns.remove(app_name)
            for acc in self.accounts:
                if app_name in acc["apps"]:
                    del acc["apps"][app_name]
            self.save_data()
            self.setup_tree_columns()
            self.refresh_tree()

    # ---------------- Copy / Delete ----------------
    def get_selected(self):
        selected = self.tree.selection()
        if not selected:
            return None
        idx = self.tree.index(selected[0])
        return idx, self.accounts[idx]

    def copy_email(self):
        sel = self.get_selected()
        if sel:
            _, acc = sel
            self.root_clipboard(acc["email"])
            pass

    def copy_password(self):
        sel = self.get_selected()
        if sel:
            _, acc = sel
            self.root_clipboard(acc["password"])
            pass

    def copy_all(self):
        sel = self.get_selected()
        if sel:
            _, acc = sel
            self.root_clipboard(acc["email"])
            self.root.after(300, lambda: self.root_clipboard(acc["password"]))
            pass

    def root_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()

    def delete_row(self):
        sel = self.get_selected()
        if sel:
            idx, acc = sel
            del self.accounts[idx]
            self.save_data()
            self.refresh_tree()
            pass


    # ---------------- Toggle Password ----------------
    def toggle_password_view(self):
        self.password_hidden = not self.password_hidden
        self.btn_toggle_pass.config(text="Show Passwords" if self.password_hidden else "Hide Passwords")
        self.refresh_tree()

    # ---------------- Developer Label ----------------
    def add_developer_label(self):
        dev_label = tk.Label(self.root, text="Developed by antonimous", fg="#888", bg="#1e1e1e", font=("Arial", 9, "italic"))
        dev_label.pack(side="bottom", pady=3)

# ---------------- Main ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = EmailAppManager(root)
    app.add_developer_label()
    root.mainloop()
