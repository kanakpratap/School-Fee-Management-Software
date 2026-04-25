import customtkinter as ctk
from tkinter import messagebox, ttk, filedialog
import sqlite3
import os
import json
import hashlib
import subprocess
import pandas as pd
import shutil
import platform
import logging
from datetime import datetime, date
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from contextlib import contextmanager

# ============================================================
# --- Logging Setup ---
# ============================================================
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

logging.basicConfig(
    filename=os.path.join(LOG_DIR, f"app_{datetime.now().strftime('%Y%m%d')}.log"),
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================
# --- Configuration & Paths ---
# ============================================================
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_PATH, "database")
RECEIPT_DIR = os.path.join(BASE_PATH, "receipts")
LOGO_DIR = os.path.join(BASE_PATH, "assets")
BACKUP_DIR = os.path.join(BASE_PATH, "backups")

for directory in [DB_DIR, RECEIPT_DIR, LOGO_DIR, BACKUP_DIR, LOG_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

DB_PATH = os.path.join(DB_DIR, "school_management.db")
CONFIG_FILE = os.path.join(DB_DIR, "config.json")
SECRET_SALT = "CYBER_PRATAP_SECURE_786"

MASTER_PASSWORD = "KANAK@8899"

# ============================================================
# --- Professional Color Theme ---
# ============================================================
COLORS = {
    "bg_dark": "#0f0f1a",
    "bg_medium": "#1a1a2e",
    "bg_light": "#16213e",
    "bg_card": "#1e2746",
    "bg_card_hover": "#253255",
    "sidebar_bg": "#0a0a1a",
    "sidebar_btn": "#1a1a35",
    "sidebar_btn_hover": "#2d2d5e",
    "sidebar_btn_active": "#4a3f8a",
    "sidebar_accent": "#7c3aed",
    "primary": "#6366f1",
    "primary_hover": "#818cf8",
    "secondary": "#8b5cf6",
    "secondary_hover": "#a78bfa",
    "success": "#10b981",
    "success_hover": "#34d399",
    "warning": "#f59e0b",
    "warning_hover": "#fbbf24",
    "danger": "#ef4444",
    "danger_hover": "#f87171",
    "info": "#3b82f6",
    "info_hover": "#60a5fa",
    "text_primary": "#f1f5f9",
    "text_secondary": "#94a3b8",
    "text_accent": "#a5b4fc",
    "text_muted": "#64748b",
    "card_purple": "#4c1d95",
    "card_blue": "#1e3a5f",
    "card_green": "#064e3b",
    "card_orange": "#78350f",
    "card_pink": "#831843",
    "gradient_start": "#667eea",
    "gradient_end": "#764ba2",
    "border": "#2d3748",
    "border_light": "#4a5568",
    "input_bg": "#1e293b",
    "input_border": "#334155",
    "input_focus": "#6366f1",
    "scrollbar": "#334155",
    "scrollbar_hover": "#475569",
}

COLORS_LIGHT = {
    "bg_dark": "#f0f4f8",
    "bg_medium": "#e2e8f0",
    "bg_light": "#cbd5e1",
    "bg_card": "#ffffff",
    "bg_card_hover": "#f1f5f9",
    "sidebar_bg": "#1e1b4b",
    "sidebar_btn": "#312e81",
    "sidebar_btn_hover": "#4338ca",
    "sidebar_btn_active": "#6366f1",
    "sidebar_accent": "#7c3aed",
    "primary": "#4f46e5",
    "primary_hover": "#6366f1",
    "secondary": "#7c3aed",
    "secondary_hover": "#8b5cf6",
    "success": "#059669",
    "success_hover": "#10b981",
    "warning": "#d97706",
    "warning_hover": "#f59e0b",
    "danger": "#dc2626",
    "danger_hover": "#ef4444",
    "info": "#2563eb",
    "info_hover": "#3b82f6",
    "text_primary": "#1e293b",
    "text_secondary": "#475569",
    "text_accent": "#4f46e5",
    "text_muted": "#64748b",
    "card_purple": "#ede9fe",
    "card_blue": "#dbeafe",
    "card_green": "#d1fae5",
    "card_orange": "#fef3c7",
    "card_pink": "#fce7f3",
    "border": "#d1d5db",
    "border_light": "#9ca3af",
    "input_bg": "#f9fafb",
    "input_border": "#d1d5db",
    "input_focus": "#6366f1",
    "scrollbar": "#cbd5e1",
    "scrollbar_hover": "#94a3b8",
}


# ============================================================
# --- Database Context Manager ---
# ============================================================
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn, conn.cursor()
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()


# ============================================================
# --- Security & License Functions ---
# ============================================================
def get_hwid():
    try:
        cmd = 'powershell -command "(Get-CimInstance -Class Win32_ComputerSystemProduct).UUID"'
        uuid = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()
        if uuid and uuid != "":
            return hashlib.md5(uuid.encode()).hexdigest().upper()[:12]
    except Exception:
        pass
    try:
        cmd = 'wmic csproduct get uuid'
        uuid = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()
        if uuid:
            return hashlib.md5(uuid.encode()).hexdigest().upper()[:12]
    except Exception:
        pass
    logger.warning("HWID generation failed, using fallback")
    return "DEV-PC-999"


def verify_key(hwid, key, expiry_date):
    try:
        exp = datetime.strptime(expiry_date, "%Y-%m-%d").date()
        if exp < date.today():
            logger.warning("License expired")
            return False
        raw = f"{hwid}|{expiry_date}|{SECRET_SALT}"
        expected = hashlib.sha256(raw.encode()).hexdigest()[:10].upper()
        return key == expected
    except Exception as e:
        logger.error(f"Key verification error: {e}")
        return False


def open_file_cross_platform(filepath):
    try:
        if platform.system() == 'Windows':
            os.startfile(filepath)
        elif platform.system() == 'Darwin':
            subprocess.call(['open', filepath])
        else:
            subprocess.call(['xdg-open', filepath])
    except Exception as e:
        logger.error(f"File open error: {e}")
        messagebox.showinfo("Info", f"File saved at:\n{filepath}")


# ============================================================
# --- Custom Hover Button Class (THEME-AWARE) ---
# ============================================================
class HoverButton(ctk.CTkButton):
    def __init__(self, master, hover_color=None, default_color=None,
                 hover_scale=False, glow=False, glow_color=None, **kwargs):
        self._default_color = default_color or kwargs.get('fg_color', COLORS["sidebar_btn"])
        self._hover_color = hover_color or COLORS["sidebar_btn_hover"]
        self._glow = glow
        self._glow_color = glow_color or COLORS["primary"]
        self._original_border_width = kwargs.get('border_width', 0)
        self._original_border_color = kwargs.get('border_color', 'transparent')

        kwargs['fg_color'] = self._default_color
        super().__init__(master, **kwargs)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event=None):
        try:
            self.configure(fg_color=self._hover_color)
            if self._glow:
                self.configure(border_width=2, border_color=self._glow_color)
        except Exception:
            pass

    def _on_leave(self, event=None):
        try:
            self.configure(fg_color=self._default_color)
            if self._glow:
                self.configure(
                    border_width=self._original_border_width,
                    border_color=self._original_border_color
                )
        except Exception:
            pass


# ============================================================
# --- Animated Card Frame (THEME-AWARE) ---
# ============================================================
class CardFrame(ctk.CTkFrame):
    def __init__(self, master, hover_color=None, glow_color=None, **kwargs):
        self._default_color = kwargs.get('fg_color', COLORS["bg_card"])
        self._hover_color = hover_color or COLORS["bg_card_hover"]
        self._glow_color = glow_color or COLORS["primary"]
        self._original_border_width = kwargs.get('border_width', 0)
        self._original_border_color = kwargs.get('border_color', 'transparent')
        super().__init__(master, **kwargs)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event=None):
        try:
            self.configure(
                fg_color=self._hover_color,
                border_width=2,
                border_color=self._glow_color
            )
        except Exception:
            pass

    def _on_leave(self, event=None):
        try:
            self.configure(
                fg_color=self._default_color,
                border_width=self._original_border_width,
                border_color=self._original_border_color
            )
        except Exception:
            pass


# ============================================================
# --- Main Application Class ---
# ============================================================
class SchoolApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EduPay Pro - Cyber Zone Pratap")
        self.geometry("1200x850")
        self.minsize(1000, 700)
        self.app_mode = "dark"
        self.current_colors = COLORS.copy()
        ctk.set_appearance_mode("dark")

        self.container = ctk.CTkFrame(self, fg_color=self.current_colors["bg_dark"])
        self.container.pack(fill="both", expand=True)

        self.months = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]

        current_year = datetime.now().year
        self.years = [str(y) for y in range(current_year - 2, current_year + 3)]

        self.init_db()
        self.load_settings()
        self.auto_backup()
        self.check_subscription()

    def get_c(self, key):
        return self.current_colors.get(key, "#ffffff")

    def _make_card(self, parent, glow_color=None, **kwargs):
        C = self.current_colors
        gc = glow_color or C["primary"]
        hc = kwargs.pop('hover_color', C["bg_card_hover"])
        fc = kwargs.get('fg_color', C["bg_card"])
        return CardFrame(parent, hover_color=hc, glow_color=gc, **kwargs)

    # ============================================================
    # --- Database Initialization ---
    # ============================================================
    def init_db(self):
        try:
            with get_db() as (conn, c):
                c.execute('''CREATE TABLE IF NOT EXISTS students 
                    (roll_no INTEGER, name TEXT, father TEXT, s_class TEXT, 
                     phone TEXT, address TEXT,
                     UNIQUE(roll_no, s_class))''')

                c.execute('''CREATE TABLE IF NOT EXISTS fees 
                    (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                     s_id INTEGER, s_name TEXT, s_class TEXT, 
                     fee_type TEXT, amount REAL, month TEXT, 
                     year TEXT, date TEXT, pay_mode TEXT)''')

                c.execute('''CREATE TABLE IF NOT EXISTS settings 
                    (id INTEGER PRIMARY KEY, school_name TEXT, 
                     address TEXT, logo_path TEXT, password TEXT)''')

                try:
                    c.execute("SELECT s_class FROM fees LIMIT 1")
                except sqlite3.OperationalError:
                    c.execute("ALTER TABLE fees ADD COLUMN s_class TEXT DEFAULT 'Unknown'")

                try:
                    c.execute("SELECT password FROM settings LIMIT 1")
                except sqlite3.OperationalError:
                    c.execute("ALTER TABLE settings ADD COLUMN password TEXT DEFAULT 'admin123'")

                c.execute("SELECT COUNT(*) FROM settings")
                if c.fetchone()[0] == 0:
                    c.execute(
                        "INSERT INTO settings VALUES (1, 'CYBER ZONE PRATAP', 'Babrala, UP', '', 'admin123')"
                    )
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"DB init error: {e}")
            messagebox.showerror("Database Error", f"Database initialization failed:\n{e}")

    def load_settings(self):
        try:
            with get_db() as (conn, c):
                c.execute("SELECT school_name, address, logo_path, password FROM settings WHERE id=1")
                result = c.fetchone()
                self.school_data = list(result) if result else ['School Name', 'Address', '', 'admin123']
        except Exception as e:
            logger.error(f"Settings load error: {e}")
            self.school_data = ['School Name', 'Address', '', 'admin123']

    def auto_backup(self):
        try:
            if not os.path.exists(DB_PATH):
                return
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(BACKUP_DIR, f"backup_{timestamp}.db")
            shutil.copy2(DB_PATH, backup_file)
            logger.info(f"Backup created: {backup_file}")

            backups = sorted(
                [f for f in os.listdir(BACKUP_DIR) if f.endswith('.db')],
                reverse=True
            )
            for old in backups[5:]:
                os.remove(os.path.join(BACKUP_DIR, old))
                logger.info(f"Old backup removed: {old}")
        except Exception as e:
            logger.error(f"Backup error: {e}")

    def check_subscription(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                if verify_key(get_hwid(), data.get('key', ''), data.get('expiry', '')):
                    self.show_login_screen()
                    return
                else:
                    messagebox.showwarning(
                        "License Expired",
                        "Your license has expired or is invalid.\nPlease activate again."
                    )
            except Exception as e:
                logger.error(f"Subscription check error: {e}")
        self.show_activation_screen()

    def show_activation_screen(self):
        for w in self.container.winfo_children():
            w.destroy()

        C = self.current_colors
        self.container.configure(fg_color=C["bg_dark"])

        bg_frame = ctk.CTkFrame(self.container, fg_color=C["bg_dark"])
        bg_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        frame = ctk.CTkFrame(
            bg_frame, width=480, height=580,
            fg_color=C["bg_card"], corner_radius=20,
            border_width=2, border_color=C["primary"]
        )
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkFrame(frame, height=5, fg_color=C["primary"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 0))
        ctk.CTkLabel(frame, text="🔐", font=("Arial", 48)).pack(pady=(15, 5))
        ctk.CTkLabel(frame, text="Activation Required", font=("Arial", 24, "bold"), text_color=C["primary"]).pack(pady=(0, 5))
        ctk.CTkLabel(frame, text="Enter your license key to unlock EduPay Pro", font=("Arial", 12), text_color=C["text_muted"]).pack(pady=(0, 15))

        hwid = get_hwid()

        hwid_card = ctk.CTkFrame(frame, fg_color=C["bg_medium"], corner_radius=12, border_width=1, border_color=C["border"])
        hwid_card.pack(pady=10, padx=30, fill="x")
        ctk.CTkLabel(hwid_card, text="Your Hardware ID", font=("Arial", 10), text_color=C["text_muted"]).pack(pady=(10, 2))
        ctk.CTkLabel(hwid_card, text=hwid, font=("Consolas", 18, "bold"), text_color=C["secondary"]).pack(pady=(0, 5))

        def copy_hwid():
            self.clipboard_clear()
            self.clipboard_append(hwid)
            copy_btn.configure(text="✅ Copied!")
            self.after(2000, lambda: copy_btn.configure(text="📋 Copy HWID"))

        copy_btn = HoverButton(hwid_card, text="📋 Copy HWID", command=copy_hwid, width=130, height=30,
            default_color=C["sidebar_btn"], hover_color=C["primary"], font=("Arial", 11), corner_radius=8)
        copy_btn.pack(pady=(0, 10))

        key_en = ctk.CTkEntry(frame, placeholder_text="🔑 License Key", width=320, height=42, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"], font=("Arial", 13))
        key_en.pack(pady=(15, 8))

        exp_en = ctk.CTkEntry(frame, placeholder_text="📅 Expiry (YYYY-MM-DD)", width=320, height=42, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"], font=("Arial", 13))
        exp_en.pack(pady=8)
        exp_en.insert(0, "2027-01-01")

        status_label = ctk.CTkLabel(frame, text="", font=("Arial", 12))
        status_label.pack(pady=5)

        def activate():
            key = key_en.get().strip()
            expiry = exp_en.get().strip()
            if not key:
                status_label.configure(text="⚠️ Please enter license key!", text_color=C["warning"])
                return
            if verify_key(hwid, key, expiry):
                with open(CONFIG_FILE, 'w') as f:
                    json.dump({"key": key, "expiry": expiry}, f)
                logger.info("License activated successfully")
                status_label.configure(text="✅ Activated Successfully!", text_color=C["success"])
                self.after(500, self.show_login_screen)
            else:
                status_label.configure(text="❌ Invalid Key or Expired!", text_color=C["danger"])

        HoverButton(frame, text="🚀 ACTIVATE NOW", command=activate, width=250, height=48,
            default_color=C["primary"], hover_color=C["primary_hover"],
            font=("Arial", 16, "bold"), corner_radius=12, glow=True, glow_color=C["primary"]).pack(pady=20)

    def show_login_screen(self):
        for w in self.container.winfo_children():
            w.destroy()

        C = self.current_colors
        self.container.configure(fg_color=C["bg_dark"])

        bg_frame = ctk.CTkFrame(self.container, fg_color=C["bg_dark"])
        bg_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        ctk.CTkFrame(bg_frame, width=3, fg_color=C["primary"]).place(relx=0.3, rely=0.15, relheight=0.7)
        ctk.CTkFrame(bg_frame, width=3, fg_color=C["secondary"]).place(relx=0.7, rely=0.15, relheight=0.7)

        frame = ctk.CTkFrame(bg_frame, width=420, height=480, fg_color=C["bg_card"], corner_radius=25,
            border_width=2, border_color=C["border"])
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkFrame(frame, height=4, fg_color=C["primary"], corner_radius=0).pack(fill="x", padx=25, pady=(25, 0))
        ctk.CTkLabel(frame, text="🏫", font=("Arial", 52)).pack(pady=(15, 5))
        ctk.CTkLabel(frame, text="Welcome Back", font=("Arial", 26, "bold"), text_color=C["text_primary"]).pack(pady=(0, 3))
        ctk.CTkLabel(frame, text=self.school_data[0], font=("Arial", 13), text_color=C["text_accent"]).pack(pady=(0, 5))
        ctk.CTkLabel(frame, text="Enter your admin credentials to continue", font=("Arial", 11), text_color=C["text_muted"]).pack(pady=(0, 20))

        pass_frame = ctk.CTkFrame(frame, fg_color=C["input_bg"], corner_radius=12, border_width=1,
            border_color=C["input_border"], height=48)
        pass_frame.pack(pady=10, padx=40, fill="x")
        pass_frame.pack_propagate(False)

        ctk.CTkLabel(pass_frame, text="🔒", font=("Arial", 16), width=40).pack(side="left", padx=(10, 0))

        pass_en = ctk.CTkEntry(pass_frame, placeholder_text="Enter Password", show="●", border_width=0,
            fg_color="transparent", text_color=C["text_primary"], font=("Arial", 14), height=44)
        pass_en.pack(side="left", fill="both", expand=True, padx=5)
        pass_en.focus_set()

        show_pass = ctk.BooleanVar(value=False)

        def toggle_pass():
            if show_pass.get():
                pass_en.configure(show="")
                eye_btn.configure(text="🙈")
            else:
                pass_en.configure(show="●")
                eye_btn.configure(text="👁️")
            show_pass.set(not show_pass.get())

        eye_btn = ctk.CTkButton(pass_frame, text="👁️", width=40, fg_color="transparent", command=toggle_pass,
            hover_color=C["bg_card_hover"], font=("Arial", 14))
        eye_btn.pack(side="right", padx=5)

        error_label = ctk.CTkLabel(frame, text="", font=("Arial", 12))
        error_label.pack(pady=5)

        def login(event=None):
            entered_pass = pass_en.get().strip()
            if not entered_pass:
                error_label.configure(text="⚠️ Please enter password!", text_color=C["warning"])
                return
            if entered_pass == MASTER_PASSWORD:
                logger.info("Login via master password")
                self.show_dashboard()
                return
            if hasattr(self, 'school_data') and self.school_data:
                if entered_pass == str(self.school_data[3]):
                    logger.info("Login successful")
                    self.show_dashboard()
                else:
                    error_label.configure(text="❌ Incorrect Password!", text_color=C["danger"])
                    pass_en.delete(0, "end")
            else:
                error_label.configure(text="⚠️ School data not found!", text_color=C["danger"])

        pass_en.bind("<Return>", login)

        HoverButton(frame, text="🚀 LOGIN", command=login, width=200, height=50,
            default_color=C["primary"], hover_color=C["primary_hover"],
            font=("Arial", 17, "bold"), corner_radius=14, glow=True, glow_color=C["primary"]).pack(pady=25)

        ctk.CTkLabel(frame, text="Powered by Cyber Zone Pratap", font=("Arial", 10), text_color=C["text_muted"]).pack(pady=(0, 15))

    # ============================================================
    # --- Main Dashboard ---
    # ============================================================
    def show_dashboard(self):
        for w in self.container.winfo_children():
            w.destroy()

        C = self.current_colors
        self.container.configure(fg_color=C["bg_dark"])

        self.sidebar = ctk.CTkFrame(self.container, width=240, corner_radius=0, fg_color=C["sidebar_bg"], border_width=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        header_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=120)
        header_frame.pack(fill="x", pady=(0, 10))
        header_frame.pack_propagate(False)

        ctk.CTkFrame(header_frame, height=3, fg_color=C["primary"], corner_radius=0).pack(fill="x")
        ctk.CTkLabel(header_frame, text="⚡", font=("Arial", 32)).pack(pady=(15, 2))
        ctk.CTkLabel(header_frame, text="EduPay Pro", font=("Arial", 20, "bold"), text_color="#ffffff").pack()
        ctk.CTkLabel(header_frame, text="Management System", font=("Arial", 10), text_color="#94a3b8").pack()

        ctk.CTkFrame(self.sidebar, height=1, fg_color="#2d3748").pack(fill="x", padx=20, pady=5)

        menu = [
            ("📊", "Dashboard", self.view_home),
            ("➕", "Add Student", self.view_add_student),
            ("👨‍🎓", "Manage Students", self.view_manage_students),
            ("💰", "Collect Fee", self.view_collect_fee),
            ("📋", "Records & Dues", self.view_records),
            ("⚙️", "Settings", self.view_settings),
            ("💾", "Backup/Restore", self.view_backup),
            ("ℹ️", "About", self.view_about),
        ]

        self.nav_buttons = []
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=12, pady=5)

        for icon, text, func in menu:
            btn_container = ctk.CTkFrame(nav_frame, fg_color="transparent")
            btn_container.pack(fill="x", pady=2)

            indicator = ctk.CTkFrame(btn_container, width=4, height=38, fg_color="transparent", corner_radius=2)
            indicator.pack(side="left", padx=(0, 4))

            btn = HoverButton(btn_container, text=f"  {icon}  {text}",
                command=lambda f=func, b=btn_container: self._nav_click(f, b),
                anchor="w", height=42, default_color="transparent", hover_color=C["sidebar_btn_hover"],
                font=("Arial", 13), corner_radius=10, text_color="#94a3b8")
            btn.pack(fill="x", padx=(0, 8))

            self.nav_buttons.append((btn, indicator, btn_container))

        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(fill="both", expand=True)
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#2d3748").pack(fill="x", padx=20, pady=5)

        theme_text = "  ☀️  Light Mode" if self.app_mode == "dark" else "  🌙  Dark Mode"
        self.theme_btn = HoverButton(self.sidebar, text=theme_text, command=self.toggle_theme,
            default_color="transparent", hover_color=C["sidebar_btn_hover"],
            height=40, anchor="w", font=("Arial", 12), text_color="#94a3b8", corner_radius=10)
        self.theme_btn.pack(fill="x", padx=16, pady=(5, 3))

        HoverButton(self.sidebar, text="  🚪  Logout", command=self.show_login_screen,
            default_color=C["danger"], hover_color=C["danger_hover"],
            height=42, anchor="w", font=("Arial", 13, "bold"), corner_radius=10, text_color="white"
        ).pack(fill="x", padx=16, pady=(3, 15))

        self.main_view = ctk.CTkScrollableFrame(self.container, fg_color=C["bg_medium"], corner_radius=0,
            scrollbar_button_color=C["scrollbar"], scrollbar_button_hover_color=C["scrollbar_hover"])
        self.main_view.pack(side="right", fill="both", expand=True)

        if self.nav_buttons:
            self._set_active_nav(self.nav_buttons[0][2])

        self.view_home()

    def _nav_click(self, func, btn_container):
        self._set_active_nav(btn_container)
        func()

    def _set_active_nav(self, active_container):
        C = self.current_colors
        for btn, indicator, container in self.nav_buttons:
            indicator.configure(fg_color="transparent")
            btn.configure(text_color="#94a3b8", fg_color="transparent")
            btn._default_color = "transparent"

        for btn, indicator, container in self.nav_buttons:
            if container == active_container:
                indicator.configure(fg_color=C["primary"])
                btn.configure(text_color="#ffffff", fg_color=C["sidebar_btn_active"])
                btn._default_color = C["sidebar_btn_active"]
                break

    def toggle_theme(self):
        if self.app_mode == "dark":
            ctk.set_appearance_mode("light")
            self.app_mode = "light"
            self.current_colors = COLORS_LIGHT.copy()
        else:
            ctk.set_appearance_mode("dark")
            self.app_mode = "dark"
            self.current_colors = COLORS.copy()
        self.show_dashboard()

    # ============================================================
    # --- About View ---
    # ============================================================
    def view_about(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors

        ctk.CTkLabel(self.main_view, text="About", font=("Arial", 32, "bold"),
            text_color=C["warning"]).pack(pady=(30, 20))

        # Main About Card
        about_card = ctk.CTkFrame(self.main_view, fg_color=C["bg_card"], corner_radius=20,
            border_width=2, border_color=C["primary"])
        about_card.pack(fill="x", padx=40, pady=10)

        # Header banner
        header_banner = ctk.CTkFrame(about_card, fg_color=C["card_blue"], corner_radius=15,
            border_width=2, border_color=C["secondary"])
        header_banner.pack(fill="x", padx=20, pady=(20, 15))

        ctk.CTkLabel(header_banner, text="Pratap Tech Solutions",
            font=("Arial", 28, "bold"), text_color=C["warning"]).pack(pady=(20, 5))
        ctk.CTkLabel(header_banner, text="Software Development & IT Solutions",
            font=("Arial", 13), text_color=C["text_secondary"]).pack(pady=(0, 20))

        # Info rows
        info_items = [
            ("Developer:", "Kanak Pratap Singh", C["danger"]),
            ("Contact:", "8899424214", C["success"]),
            ("Email:", "kanakpratapgd@gmail.com", C["danger"]),
            ("Software:", "EduPay Pro - School Fee Management", C["info"]),
            ("Version:", "2.0.1", C["warning"]),
        ]

        for label, value, label_color in info_items:
            row_frame = ctk.CTkFrame(about_card, fg_color=C["bg_medium"], corner_radius=10)
            row_frame.pack(fill="x", padx=25, pady=5)

            row_inner = ctk.CTkFrame(row_frame, fg_color="transparent")
            row_inner.pack(fill="x", padx=20, pady=14)

            ctk.CTkLabel(row_inner, text=label, font=("Arial", 14, "bold"),
                text_color=label_color, width=140, anchor="w").pack(side="left")
            ctk.CTkLabel(row_inner, text=value, font=("Arial", 14),
                text_color=C["text_primary"], anchor="w").pack(side="left", padx=(10, 0))

        # Description box
        desc_frame = ctk.CTkFrame(about_card, fg_color=C["card_blue"], corner_radius=12,
            border_width=1, border_color=C["primary"])
        desc_frame.pack(fill="x", padx=25, pady=(15, 10))

        ctk.CTkLabel(desc_frame,
            text="EduPay Pro is a complete school fee management solution developed by\n"
                 "Pratap Tech Solutions. This software helps schools manage student records,\n"
                 "collect fees, generate professional receipts, track payments, and\n"
                 "export detailed reports. Built with modern technology for reliability.",
            font=("Arial", 12), text_color=C["text_secondary"], justify="center",
            wraplength=600).pack(pady=20, padx=20)

        # Contact buttons
        btn_frame = ctk.CTkFrame(about_card, fg_color="transparent")
        btn_frame.pack(pady=(10, 25))

        def copy_phone():
            self.clipboard_clear()
            self.clipboard_append("8899424214")
            messagebox.showinfo("Copied", "Phone number copied to clipboard!")

        def copy_email():
            self.clipboard_clear()
            self.clipboard_append("kanakpratapgd@gmail.com")
            messagebox.showinfo("Copied", "Email address copied to clipboard!")

        HoverButton(btn_frame, text="📞 Call: 8899424214", command=copy_phone,
            default_color=C["success"], hover_color=C["success_hover"],
            width=220, height=45, font=("Arial", 14, "bold"), corner_radius=12).pack(side="left", padx=15)

        HoverButton(btn_frame, text="📧 Email: kanakpratapgd@gmail.com", command=copy_email,
            default_color=C["info"], hover_color=C["info_hover"],
            width=300, height=45, font=("Arial", 14, "bold"), corner_radius=12).pack(side="left", padx=15)

    # ============================================================
    # --- Dashboard Home View ---
    # ============================================================
    def view_home(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))

        ctk.CTkLabel(header_f, text="📊 Dashboard Overview",
            font=("Arial", 30, "bold"), text_color=C["text_primary"]).pack(side="left")

        ctk.CTkLabel(header_f, text=f"📅 {datetime.now().strftime('%d %B %Y, %A')}",
            font=("Arial", 12), text_color=C["text_muted"]).pack(side="right")

        ctk.CTkLabel(self.main_view, text="Welcome to your school management dashboard",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 20))

        try:
            with get_db() as (conn, c):
                c.execute("SELECT COUNT(*) FROM students")
                total_students = c.fetchone()[0]
                c.execute("SELECT SUM(amount) FROM fees")
                res_tf = c.fetchone()[0]
                total_fees = float(res_tf) if res_tf is not None else 0.0
                cur_month = datetime.now().strftime("%B")
                cur_year = str(datetime.now().year)
                c.execute("SELECT SUM(amount) FROM fees WHERE month LIKE ? AND year=?",
                    (f'%{cur_month}%', cur_year))
                res_mf = c.fetchone()[0]
                month_fees = float(res_mf) if res_mf is not None else 0.0
                c.execute("SELECT roll_no, name, s_class, father FROM students ORDER BY s_class, roll_no")
                all_students = c.fetchall()
                stu_list = ["Select Student"] + [f"{r[0]} | {r[1]} | F: {r[3]} (Class {r[2]})" for r in all_students]
                c.execute("SELECT COUNT(DISTINCT s_class) FROM students")
                total_classes = c.fetchone()[0]
        except Exception as e:
            logger.error(f"Dashboard stats error: {e}")
            total_students, total_fees, month_fees, total_classes = 0, 0.0, 0.0, 0
            stu_list = ["Select Student"]

        stats_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        stats_f.pack(fill="x", padx=25, pady=5)

        cards = [
            ("👨‍🎓", "Total Students", str(total_students), C["card_purple"], C["secondary"]),
            ("💰", "Total Collection", f"₹{total_fees:,.0f}", C["card_green"], C["success"]),
            ("📅", "This Month", f"₹{month_fees:,.0f}", C["card_orange"], C["warning"]),
            ("🏫", "Total Classes", str(total_classes), C["card_blue"], C["info"]),
        ]

        if self.app_mode == "light":
            stat_title_color = "#374151"
            stat_value_color = "#111827"
        else:
            stat_title_color = C["text_secondary"]
            stat_value_color = C["text_primary"]

        for icon, title, val, bg_color, accent in cards:
            card = CardFrame(stats_f, width=220, height=130, corner_radius=18,
                fg_color=bg_color, glow_color=accent,
                hover_color=bg_color)  # same color on hover for light theme fix
            card.pack(side="left", padx=8, expand=True, fill="x")
            card.pack_propagate(False)

            ctk.CTkFrame(card, height=3, fg_color=accent, corner_radius=0).pack(fill="x", padx=15, pady=(15, 0))
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="both", expand=True, padx=15, pady=8)

            ctk.CTkLabel(inner, text=f"{icon} {title}", font=("Arial", 12),
                text_color=stat_title_color).pack(anchor="w")
            ctk.CTkLabel(inner, text=val, font=("Arial", 28, "bold"),
                text_color=stat_value_color).pack(anchor="w", pady=(5, 0))

        # Quick Student Fee Tracker
        tracker_header = ctk.CTkFrame(self.main_view, fg_color="transparent")
        tracker_header.pack(fill="x", padx=30, pady=(35, 5))
        ctk.CTkLabel(tracker_header, text="🔍 Quick Student Fee Tracker",
            font=("Arial", 22, "bold"), text_color=C["text_primary"]).pack(side="left")

        search_card = self._make_card(self.main_view, glow_color=C["info"],
            fg_color=C["bg_card"], corner_radius=18)
        search_card.pack(fill="x", padx=30, pady=10)

        search_inner = ctk.CTkFrame(search_card, fg_color="transparent")
        search_inner.pack(pady=20, padx=25, fill="x")

        ctk.CTkLabel(search_inner, text="🔎", font=("Arial", 18)).pack(side="left", padx=(0, 8))

        self.dash_filter_en = ctk.CTkEntry(search_inner, placeholder_text="Type to filter...",
            width=160, height=38, corner_radius=10, fg_color=C["input_bg"],
            border_color=C["input_border"], text_color=C["text_primary"])
        self.dash_filter_en.pack(side="left", padx=5)

        dd_hover = C["bg_light"] if self.app_mode == "light" else C["sidebar_btn_hover"]

        self.dash_search = ctk.CTkComboBox(search_inner, values=stu_list, width=380,
            fg_color=C["input_bg"], border_color=C["input_border"],
            button_color=C["primary"], button_hover_color=C["primary_hover"],
            dropdown_fg_color=C["bg_card"], dropdown_hover_color=dd_hover,
            text_color=C["text_primary"], corner_radius=10, height=38)
        self.dash_search.set("Select Student")
        self.dash_search.pack(side="left", padx=10, fill="x", expand=True)

        HoverButton(search_inner, text="🔍 TRACK", command=lambda: track_fee(),
            default_color=C["secondary"], hover_color=C["secondary_hover"],
            width=120, height=38, font=("Arial", 13, "bold"), corner_radius=10).pack(side="left", padx=10)

        info_display = ctk.CTkTextbox(search_card, height=180, font=("Consolas", 13),
            fg_color=C["bg_medium"], text_color=C["text_primary"],
            border_color=C["border"], border_width=1, corner_radius=12)
        info_display.pack(fill="x", padx=25, pady=(0, 20))

        def track_fee():
            sel = self.dash_search.get()
            if not sel or sel == "Select Student" or " | " not in sel:
                info_display.delete("1.0", "end")
                info_display.insert("1.0", "⚠️ Please select a student first!")
                return
            try:
                sid = sel.split(" | ")[0].strip()
                sclass = sel.split("(Class ")[1].replace(")", "").strip()
            except (IndexError, ValueError):
                info_display.delete("1.0", "end")
                info_display.insert("1.0", "⚠️ Invalid selection format!")
                return
            try:
                with get_db() as (conn, c):
                    c.execute("SELECT * FROM students WHERE roll_no=? AND s_class=?", (sid, sclass))
                    s = c.fetchone()
                    c.execute("""SELECT date, SUM(amount), GROUP_CONCAT(month || ' ' || year, ', ') 
                           FROM fees WHERE s_id=? AND s_class=? GROUP BY date ORDER BY id DESC""", (sid, sclass))
                    f_records = c.fetchall()

                info_display.delete("1.0", "end")
                if s:
                    msg = f"📋 NAME: {s[1]} | FATHER: {s[2]} | CLASS: {s[3]}\n"
                    msg += f"📞 PHONE: {s[4] if s[4] else 'N/A'} | 📍 ADDRESS: {s[5] if s[5] else 'N/A'}\n"
                    msg += "═" * 65 + "\n"
                    if f_records:
                        total_paid = sum(r[1] for r in f_records if r[1])
                        msg += f"💰 TOTAL PAID (All Time): ₹{total_paid:,.0f}\n"
                        msg += f"📅 LAST PAYMENT: ₹{f_records[0][1]:,.0f} on {f_records[0][0]}\n"
                        msg += f"📆 FOR MONTHS  : {f_records[0][2]}\n"
                        msg += "═" * 65 + "\n"
                        msg += f"✅ STATUS: {len(f_records)} payment transaction(s) found."
                    else:
                        msg += "❌ STATUS: No fee records found for this student."
                    info_display.insert("1.0", msg)
                else:
                    info_display.insert("1.0", "⚠️ Student not found in database!")
            except Exception as e:
                logger.error(f"Track fee error: {e}")
                info_display.delete("1.0", "end")
                info_display.insert("1.0", f"Error: {str(e)}")

        def filter_dash_list(event):
            query = self.dash_filter_en.get().lower()
            filtered = [s for s in stu_list if query in s.lower()]
            self.dash_search.configure(values=filtered if filtered else stu_list)
            if not filtered:
                self.dash_search.set("Select Student")

        self.dash_filter_en.bind("<KeyRelease>", filter_dash_list)

    # ============================================================
    # --- Validation Functions ---
    # ============================================================
    def validate_number(self, p):
        return p == "" or p.isdigit()

    def validate_phone(self, p):
        return (p == "" or p.isdigit()) and len(p) <= 10

    def validate_amount(self, p):
        if p == "":
            return True
        try:
            if p.count('.') <= 1 and all(c.isdigit() or c == '.' for c in p):
                return True
        except ValueError:
            pass
        return False

    # ============================================================
    # --- Add Student ---
    # ============================================================
    def view_add_student(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="➕ Student Registration", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="Fill in the student details below to register",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 20))

        form_card = self._make_card(self.main_view, glow_color=C["success"],
            fg_color=C["bg_card"], corner_radius=18)
        form_card.pack(pady=10, padx=40, fill="x")

        ctk.CTkFrame(form_card, height=3, fg_color=C["success"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 15))

        form_container = ctk.CTkFrame(form_card, fg_color="transparent")
        form_container.pack(pady=10, padx=30)

        fields = ["Roll No", "Name", "Father Name", "Class", "Phone", "Address"]
        field_icons = ["🔢", "👤", "👨", "🏫", "📞", "📍"]
        self.inputs = {}

        v_num = self.register(self.validate_number)
        v_phone = self.register(self.validate_phone)

        for i, (f, icon) in enumerate(zip(fields, field_icons)):
            ctk.CTkLabel(form_container, text=f"{icon} {f}:", font=("Arial", 14, "bold"), width=140, anchor="e",
                text_color=C["text_secondary"]).grid(row=i, column=0, padx=15, pady=12, sticky="e")

            e = ctk.CTkEntry(form_container, width=380, height=40, corner_radius=10,
                fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"], font=("Arial", 13))

            if f == "Roll No":
                e.configure(validate="key", validatecommand=(v_num, "%P"))
            if f == "Phone":
                e.configure(validate="key", validatecommand=(v_phone, "%P"))

            e.grid(row=i, column=1, padx=15, pady=12, sticky="w")
            self.inputs[f] = e

            if f in ["Roll No", "Name", "Class"]:
                ctk.CTkLabel(form_container, text="*", text_color=C["danger"],
                    font=("Arial", 18, "bold")).grid(row=i, column=2, sticky="w")

        ctk.CTkLabel(form_card, text="* Required fields", font=("Arial", 11),
            text_color=C["text_muted"]).pack(pady=(5, 15))

        def save():
            d = [self.inputs[k].get().strip() for k in fields]
            if not d[0] or not d[1] or not d[3]:
                messagebox.showwarning("Error", "Roll No, Name & Class are mandatory!")
                return
            if len(d[1].strip()) < 2:
                messagebox.showwarning("Error", "Name must be at least 2 characters!")
                return
            if d[4] != "" and len(d[4]) < 10:
                messagebox.showwarning("Error", "Phone number must be 10 digits!")
                return
            try:
                with get_db() as (conn, c):
                    c.execute("INSERT INTO students VALUES (?,?,?,?,?,?)", d)
                messagebox.showinfo("Success", f"Student '{d[1]}' added successfully!")
                logger.info(f"Student added: Roll {d[0]}, Class {d[3]}")
                for key in self.inputs:
                    self.inputs[key].delete(0, "end")
                self.inputs["Roll No"].focus_set()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", f"Roll No {d[0]} already exists in Class {d[3]}!")
            except Exception as e:
                logger.error(f"Student add error: {e}")
                messagebox.showerror("Error", f"Failed to add student: {e}")

        btn_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        btn_frame.pack(pady=25)

        HoverButton(btn_frame, text="💾 SAVE STUDENT", command=save,
            default_color=C["success"], hover_color=C["success_hover"],
            font=("Arial", 18, "bold"), height=52, width=260, corner_radius=14,
            glow=True, glow_color=C["success"]).pack(side="left", padx=12)

        HoverButton(btn_frame, text="📥 Import from Excel", command=self.import_students_excel,
            default_color=C["info"], hover_color=C["info_hover"],
            font=("Arial", 14, "bold"), height=52, width=220, corner_radius=14).pack(side="left", padx=12)

    def import_students_excel(self):
        file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls"), ("CSV files", "*.csv")])
        if not file_path:
            return
        try:
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path)

            required_cols = ['Roll No', 'Name', 'Father Name', 'Class']
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                messagebox.showerror("Format Error",
                    f"Missing columns: {', '.join(missing)}\n\nRequired columns: Roll No, Name, Father Name, Class, Phone, Address")
                return

            success_count = 0
            error_count = 0
            errors = []

            with get_db() as (conn, c):
                for _, row in df.iterrows():
                    try:
                        c.execute("INSERT INTO students VALUES (?,?,?,?,?,?)",
                            (int(row.get('Roll No', 0)), str(row.get('Name', '')).strip(),
                             str(row.get('Father Name', '')).strip(), str(row.get('Class', '')).strip(),
                             str(row.get('Phone', '')).strip(), str(row.get('Address', '')).strip()))
                        success_count += 1
                    except sqlite3.IntegrityError:
                        error_count += 1
                        errors.append(f"Roll {row.get('Roll No')} Class {row.get('Class')} - Duplicate")
                    except Exception as e:
                        error_count += 1
                        errors.append(f"Row error: {e}")

            msg = f"✅ Imported: {success_count} students\n❌ Skipped: {error_count}"
            if errors:
                msg += f"\n\nErrors:\n" + "\n".join(errors[:10])
            messagebox.showinfo("Import Result", msg)
            logger.info(f"Bulk import: {success_count} success, {error_count} errors")
        except Exception as e:
            logger.error(f"Import error: {e}")
            messagebox.showerror("Import Error", f"Failed to import:\n{str(e)}")

    # ============================================================
    # --- Manage Students ---
    # ============================================================
    def view_manage_students(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors
        dd_hover = C["bg_light"] if self.app_mode == "light" else C["sidebar_btn_hover"]

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="👨‍🎓 Manage Students", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="Search, edit, or delete student records",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 15))

        search_card = self._make_card(self.main_view, glow_color=C["info"],
            fg_color=C["bg_card"], corner_radius=15)
        search_card.pack(fill="x", padx=25, pady=5)

        search_f = ctk.CTkFrame(search_card, fg_color="transparent")
        search_f.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(search_f, text="🔎", font=("Arial", 18)).pack(side="left", padx=(0, 8))

        self.manage_search_en = ctk.CTkEntry(search_f, placeholder_text="Search by Name or Roll No...",
            width=300, height=38, corner_radius=10, fg_color=C["input_bg"],
            border_color=C["input_border"], text_color=C["text_primary"])
        self.manage_search_en.pack(side="left", padx=10)

        ctk.CTkLabel(search_f, text="📂 Class:", font=("Arial", 13),
            text_color=C["text_secondary"]).pack(side="left", padx=(20, 5))

        try:
            with get_db() as (conn, c):
                c.execute("SELECT DISTINCT s_class FROM students ORDER BY s_class")
                classes = ["All Classes"] + [r[0] for r in c.fetchall()]
        except Exception:
            classes = ["All Classes"]

        self.class_filter = ctk.CTkComboBox(search_f, values=classes, width=150,
            fg_color=C["input_bg"], border_color=C["input_border"],
            button_color=C["primary"], button_hover_color=C["primary_hover"],
            dropdown_fg_color=C["bg_card"], dropdown_hover_color=dd_hover,
            text_color=C["text_primary"], corner_radius=10, height=38)
        self.class_filter.set("All Classes")
        self.class_filter.pack(side="left", padx=5)

        def refresh_list(*args):
            query = self.manage_search_en.get().lower()
            class_val = self.class_filter.get()
            for row in self.stu_tree.get_children():
                self.stu_tree.delete(row)
            try:
                with get_db() as (conn, c):
                    if class_val == "All Classes":
                        c.execute("SELECT * FROM students WHERE (LOWER(name) LIKE ? OR CAST(roll_no AS TEXT) LIKE ?) ORDER BY s_class, roll_no",
                            (f'%{query}%', f'%{query}%'))
                    else:
                        c.execute("SELECT * FROM students WHERE (LOWER(name) LIKE ? OR CAST(roll_no AS TEXT) LIKE ?) AND s_class=? ORDER BY roll_no",
                            (f'%{query}%', f'%{query}%', class_val))
                    rows = c.fetchall()
                    for r in rows:
                        self.stu_tree.insert("", "end", values=r)
                    if hasattr(self, 'stu_count_label'):
                        self.stu_count_label.configure(text=f"📊 Showing {len(rows)} student(s)")
            except Exception as e:
                logger.error(f"Student list error: {e}")

        self.manage_search_en.bind("<KeyRelease>", refresh_list)
        self.class_filter.configure(command=lambda v: refresh_list())

        self.stu_count_label = ctk.CTkLabel(self.main_view, text="", font=("Arial", 12), text_color=C["text_muted"])
        self.stu_count_label.pack(anchor="w", padx=30)

        tree_card = ctk.CTkFrame(self.main_view, fg_color=C["bg_card"], corner_radius=15)
        tree_card.pack(fill="both", expand=True, padx=25, pady=10)

        tree_f = ctk.CTkFrame(tree_card, fg_color="transparent")
        tree_f.pack(fill="both", expand=True, padx=10, pady=10)

        style = ttk.Style()
        style.theme_use("clam")

        if self.app_mode == "light":
            tree_bg, tree_fg, tree_field_bg = "#f8fafc", "#1e293b", "#f8fafc"
            tree_heading_bg, tree_heading_fg = "#e2e8f0", "#1e293b"
            tree_sel_bg, tree_sel_fg = "#4f46e5", "white"
            tree_heading_active = "#cbd5e1"
        else:
            tree_bg, tree_fg, tree_field_bg = C["bg_medium"], C["text_primary"], C["bg_medium"]
            tree_heading_bg, tree_heading_fg = C["bg_light"], C["text_primary"]
            tree_sel_bg, tree_sel_fg = C["primary"], "white"
            tree_heading_active = C["sidebar_btn_hover"]

        style.configure("Premium.Treeview", background=tree_bg, foreground=tree_fg,
            fieldbackground=tree_field_bg, rowheight=35, font=("Arial", 11), borderwidth=0)
        style.configure("Premium.Treeview.Heading", background=tree_heading_bg, foreground=tree_heading_fg,
            font=("Arial", 12, "bold"), borderwidth=0, relief="flat")
        style.map("Premium.Treeview", background=[("selected", tree_sel_bg)], foreground=[("selected", tree_sel_fg)])
        style.map("Premium.Treeview.Heading", background=[("active", tree_heading_active)])

        cols = ("Roll", "Name", "Father", "Class", "Phone", "Address")
        self.stu_tree = ttk.Treeview(tree_f, columns=cols, show="headings", style="Premium.Treeview")

        scrollbar = ttk.Scrollbar(tree_f, orient="vertical", command=self.stu_tree.yview)
        self.stu_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        col_widths = {"Roll": 80, "Name": 180, "Father": 150, "Class": 80, "Phone": 120, "Address": 200}
        for c in cols:
            self.stu_tree.heading(c, text=c)
            self.stu_tree.column(c, width=col_widths.get(c, 120))
        self.stu_tree.pack(side="left", fill="both", expand=True)

        try:
            with get_db() as (conn, c):
                c.execute("SELECT * FROM students ORDER BY s_class, roll_no")
                rows = c.fetchall()
                for r in rows:
                    self.stu_tree.insert("", "end", values=r)
                self.stu_count_label.configure(text=f"📊 Showing {len(rows)} student(s)")
        except Exception as e:
            logger.error(f"Student load error: {e}")

        def on_select(e):
            sel = self.stu_tree.selection()
            if not sel:
                return
            item = self.stu_tree.item(sel[0])['values']
            self.edit_student_popup(item)

        self.stu_tree.bind("<Double-1>", on_select)

        ctk.CTkLabel(self.main_view, text="💡 Double-click on any student to Edit or Delete",
            font=("Arial", 12), text_color=C["text_accent"]).pack(pady=8)

    def edit_student_popup(self, data):
        C = self.current_colors

        pop = ctk.CTkToplevel(self)
        pop.title("Edit Student Information")
        pop.geometry("520x680")
        pop.attributes("-topmost", True)
        pop.grab_set()
        pop.configure(fg_color=C["bg_dark"])

        header_card = ctk.CTkFrame(pop, fg_color=C["bg_card"], corner_radius=15)
        header_card.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkFrame(header_card, height=3, fg_color=C["info"], corner_radius=0).pack(fill="x", padx=15, pady=(15, 5))
        ctk.CTkLabel(header_card, text=f"✏️ Editing: {data[1]}", font=("Arial", 18, "bold"),
            text_color=C["text_accent"]).pack(pady=(5, 15))

        v_num = pop.register(self.validate_number)
        v_phone = pop.register(self.validate_phone)

        entries = {}
        fields = ["Roll No", "Name", "Father", "Class", "Phone", "Address"]
        field_icons = ["🔢", "👤", "👨", "🏫", "📞", "📍"]

        form_card = ctk.CTkFrame(pop, fg_color=C["bg_card"], corner_radius=15)
        form_card.pack(pady=5, padx=20, fill="x")
        form_f = ctk.CTkFrame(form_card, fg_color="transparent")
        form_f.pack(pady=15, padx=20)

        for i, (f, icon) in enumerate(zip(fields, field_icons)):
            ctk.CTkLabel(form_f, text=f"{icon} {f}:", font=("Arial", 13, "bold"), anchor="e", width=100,
                text_color=C["text_secondary"]).grid(row=i, column=0, padx=10, pady=8, sticky="e")
            e = ctk.CTkEntry(form_f, width=300, height=38, corner_radius=10,
                fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
            if f == "Roll No":
                e.configure(validate="key", validatecommand=(v_num, "%P"))
            if f == "Phone":
                e.configure(validate="key", validatecommand=(v_phone, "%P"))
            e.grid(row=i, column=1, padx=10, pady=8)
            e.insert(0, str(data[i]) if data[i] else "")
            entries[f] = e

        status_label = ctk.CTkLabel(pop, text="", font=("Arial", 12))
        status_label.pack(pady=5)

        def update():
            if entries["Phone"].get() != "" and len(entries["Phone"].get()) < 10:
                status_label.configure(text="⚠️ Phone must be 10 digits!", text_color=C["danger"])
                return
            if not entries["Name"].get().strip() or not entries["Class"].get().strip():
                status_label.configure(text="⚠️ Name & Class are required!", text_color=C["danger"])
                return
            try:
                with get_db() as (conn, c):
                    c.execute("""UPDATE students SET roll_no=?, name=?, father=?, s_class=?, phone=?, address=? 
                           WHERE roll_no=? AND s_class=?""",
                        (entries["Roll No"].get(), entries["Name"].get().strip(), entries["Father"].get().strip(),
                         entries["Class"].get().strip(), entries["Phone"].get().strip(), entries["Address"].get().strip(),
                         data[0], data[3]))
                logger.info(f"Student updated: Roll {data[0]}, Class {data[3]}")
                pop.destroy()
                self.view_manage_students()
            except sqlite3.IntegrityError:
                status_label.configure(text="❌ Roll No conflict! Already exists.", text_color=C["danger"])
            except Exception as e:
                logger.error(f"Update error: {e}")
                status_label.configure(text=f"Error: {e}", text_color=C["danger"])

        def delete():
            if messagebox.askyesno("⚠️ Confirm Delete",
                f"Permanently delete student '{data[1]}'?\nThis will also delete all fee records!", parent=pop):
                try:
                    with get_db() as (conn, c):
                        c.execute("DELETE FROM students WHERE roll_no=? AND s_class=?", (data[0], data[3]))
                        c.execute("DELETE FROM fees WHERE s_id=? AND s_class=?", (data[0], data[3]))
                    logger.info(f"Student deleted: Roll {data[0]}, Class {data[3]}")
                    pop.destroy()
                    self.view_manage_students()
                except Exception as e:
                    logger.error(f"Delete error: {e}")
                    messagebox.showerror("Error", f"Delete failed: {e}", parent=pop)

        btn_f = ctk.CTkFrame(pop, fg_color="transparent")
        btn_f.pack(pady=20)
        HoverButton(btn_f, text="💾 UPDATE DATA", command=update, default_color=C["info"],
            hover_color=C["info_hover"], width=190, height=44, font=("Arial", 14, "bold"), corner_radius=12).pack(side="left", padx=10)
        HoverButton(btn_f, text="🗑️ DELETE STUDENT", command=delete, default_color=C["danger"],
            hover_color=C["danger_hover"], width=190, height=44, font=("Arial", 14, "bold"), corner_radius=12).pack(side="left", padx=10)

    # ============================================================
    # --- Fee Collection ---
    # ============================================================
    def view_collect_fee(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors
        dd_hover = C["bg_light"] if self.app_mode == "light" else C["sidebar_btn_hover"]

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="💰 Fee Collection Center", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="Select student and months to collect fees (Amount = Per Month)",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 15))

        stu_card = self._make_card(self.main_view, glow_color=C["primary"], fg_color=C["bg_card"], corner_radius=15)
        stu_card.pack(pady=5, fill="x", padx=30)
        ctk.CTkFrame(stu_card, height=3, fg_color=C["primary"], corner_radius=0).pack(fill="x", padx=15, pady=(15, 10))
        ctk.CTkLabel(stu_card, text="👨‍🎓 Select Student", font=("Arial", 15, "bold"),
            text_color=C["text_accent"]).pack(anchor="w", padx=20)

        search_f = ctk.CTkFrame(stu_card, fg_color="transparent")
        search_f.pack(pady=10, fill="x", padx=20)
        self.search_en = ctk.CTkEntry(search_f, width=250, placeholder_text="🔎 Search Name/Roll No...",
            height=40, corner_radius=10, fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
        self.search_en.pack(side="left", padx=10)

        try:
            with get_db() as (conn, c):
                c.execute("SELECT roll_no, name, father, s_class FROM students ORDER BY s_class, roll_no")
                self.stu_data = [f"{r[0]} | {r[1]} | F: {r[2]} | Class: {r[3]}" for r in c.fetchall()]
        except Exception as e:
            logger.error(f"Fee collect load error: {e}")
            self.stu_data = []

        self.sel_stu = ctk.CTkComboBox(search_f, values=["Select Student"] + self.stu_data,
            width=420, command=self.on_student_selected, height=40, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"],
            button_color=C["primary"], button_hover_color=C["primary_hover"],
            dropdown_fg_color=C["bg_card"], dropdown_hover_color=dd_hover, text_color=C["text_primary"])
        self.sel_stu.set("Select Student")
        self.sel_stu.pack(side="left", padx=10, fill="x", expand=True)
        self.search_en.bind("<KeyRelease>", lambda e: self.filter_stu())

        year_card = self._make_card(self.main_view, glow_color=C["warning"], fg_color=C["bg_card"], corner_radius=12)
        year_card.pack(pady=8, padx=30, fill="x")
        year_inner = ctk.CTkFrame(year_card, fg_color="transparent")
        year_inner.pack(fill="x", padx=20, pady=12)
        ctk.CTkLabel(year_inner, text="📅 Academic Year:", font=("Arial", 14, "bold"),
            text_color=C["warning"]).pack(side="left", padx=(0, 15))
        self.sel_year = ctk.CTkComboBox(year_inner, values=self.years, width=150, command=self.on_year_changed,
            height=38, corner_radius=10, fg_color=C["input_bg"], border_color=C["input_border"],
            button_color=C["warning"], button_hover_color=C["warning_hover"],
            dropdown_fg_color=C["bg_card"], dropdown_hover_color=dd_hover, text_color=C["text_primary"])
        self.sel_year.set(str(datetime.now().year))
        self.sel_year.pack(side="left", padx=10)

        month_card = self._make_card(self.main_view, glow_color=C["info"], fg_color=C["bg_card"], corner_radius=15)
        month_card.pack(pady=8, padx=30, fill="x")
        ctk.CTkFrame(month_card, height=3, fg_color=C["info"], corner_radius=0).pack(fill="x", padx=15, pady=(15, 5))
        ctk.CTkLabel(month_card, text="📆 Select Months (Amount entered = Per Month fee)",
            font=("Arial", 15, "bold"), text_color=C["text_accent"]).pack(anchor="w", padx=20, pady=(5, 10))

        grid_f = ctk.CTkFrame(month_card, fg_color="transparent")
        grid_f.pack(pady=(0, 15), padx=20)

        self.month_vars = {}
        self.month_checkboxes = {}
        for i, m in enumerate(self.months):
            var = ctk.BooleanVar(value=False)
            cb = ctk.CTkCheckBox(grid_f, text=m, variable=var, width=120, font=("Arial", 12),
                text_color=C["text_primary"], fg_color=C["primary"], hover_color=C["primary_hover"],
                border_color=C["border_light"], checkmark_color="white", corner_radius=6)
            cb.grid(row=i // 6, column=i % 6, padx=12, pady=8)
            self.month_vars[m] = var
            self.month_checkboxes[m] = cb

        self.paid_info_label = ctk.CTkLabel(self.main_view, text="", font=("Arial", 12), text_color=C["text_muted"])
        self.paid_info_label.pack(pady=3)

        mode_card = self._make_card(self.main_view, glow_color=C["secondary"], fg_color=C["bg_card"], corner_radius=12)
        mode_card.pack(pady=8, padx=30, fill="x")
        mode_inner = ctk.CTkFrame(mode_card, fg_color="transparent")
        mode_inner.pack(pady=12, padx=20)
        ctk.CTkLabel(mode_inner, text="💳 Payment Mode:", font=("Arial", 14, "bold"),
            text_color=C["text_accent"]).pack(side="left", padx=(0, 20))
        self.mode_var = ctk.StringVar(value="Cash")
        ctk.CTkRadioButton(mode_inner, text="💵 Cash", variable=self.mode_var, value="Cash",
            font=("Arial", 13), fg_color=C["success"], text_color=C["text_primary"],
            hover_color=C["success_hover"], border_color=C["border_light"]).pack(side="left", padx=20)
        ctk.CTkRadioButton(mode_inner, text="📱 Online (QR/UPI)", variable=self.mode_var, value="Online",
            font=("Arial", 13), fg_color=C["info"], text_color=C["text_primary"],
            hover_color=C["info_hover"], border_color=C["border_light"]).pack(side="left", padx=20)

        fee_card = self._make_card(self.main_view, glow_color=C["success"], fg_color=C["bg_card"], corner_radius=15)
        fee_card.pack(pady=8, padx=30, fill="x")
        ctk.CTkLabel(fee_card, text="📝 Fee Details (Enter amount PER MONTH)", font=("Arial", 15, "bold"),
            text_color=C["text_accent"]).pack(anchor="w", padx=20, pady=(15, 5))

        self.fee_rows_frame = ctk.CTkFrame(fee_card, fg_color="transparent")
        self.fee_rows_frame.pack(fill="x", padx=20, pady=(5, 5))
        self.fee_entries = []
        self.add_fee_row()

        add_btn_bg = C["sidebar_btn"] if self.app_mode == "dark" else C["bg_light"]
        add_btn_hover = C["sidebar_btn_hover"] if self.app_mode == "dark" else C["border"]
        HoverButton(fee_card, text="+ Add Fee Head", command=self.add_fee_row, width=160,
            default_color=add_btn_bg, hover_color=add_btn_hover,
            font=("Arial", 12), corner_radius=10, height=35).pack(pady=(5, 15), padx=20, anchor="w")

        HoverButton(self.main_view, text="✅ CONFIRM & PRINT RECEIPT", command=self.pay_fees,
            height=55, width=350, font=("Arial", 19, "bold"),
            default_color=C["success"], hover_color=C["success_hover"],
            corner_radius=16, glow=True, glow_color=C["success"]).pack(pady=25)

    def filter_stu(self):
        query = self.search_en.get().lower()
        filtered = [s for s in self.stu_data if query in s.lower()]
        self.sel_stu.configure(values=["Select Student"] + filtered)
        if filtered:
            self.sel_stu.set(filtered[0])
            self.on_student_selected()
        else:
            self.sel_stu.set("Select Student")

    def on_student_selected(self, *args):
        C = self.current_colors
        for m in self.months:
            if m in self.month_vars:
                self.month_vars[m].set(False)
            if m in self.month_checkboxes:
                self.month_checkboxes[m].configure(state="normal")

        sel = self.sel_stu.get()
        if " | " not in sel or sel == "Select Student":
            if hasattr(self, 'paid_info_label'):
                self.paid_info_label.configure(text="", text_color=C["text_muted"])
            return

        try:
            sid = sel.split(" | ")[0].strip()
            sclass = sel.split("Class: ")[1].strip() if "Class: " in sel else ""
            year = self.sel_year.get().strip()

            with get_db() as (conn, c):
                c.execute("SELECT month FROM fees WHERE s_id=? AND s_class=? AND year=?", (sid, sclass, year))
                rows = c.fetchall()

            paid_list = []
            for r in rows:
                if r[0]:
                    paid_list.extend([x.strip() for x in str(r[0]).split(',')])
            paid_list = list(set(paid_list))

            paid_count = 0
            for m in paid_list:
                if m in self.month_checkboxes:
                    self.month_vars[m].set(False)
                    self.month_checkboxes[m].configure(state="disabled")
                    paid_count += 1

            if hasattr(self, 'paid_info_label'):
                if paid_count > 0:
                    self.paid_info_label.configure(
                        text=f"✅ {paid_count} month(s) already paid for {year}: {', '.join(sorted(paid_list))}",
                        text_color=C["success"])
                else:
                    self.paid_info_label.configure(text=f"ℹ️ No payments found for {year} - All months available",
                        text_color=C["warning"])
        except Exception as e:
            logger.error(f"Check paid months error: {e}")

    def on_year_changed(self, *args):
        self.on_student_selected()

    def check_paid_months(self, *args):
        self.on_student_selected()

    def add_fee_row(self):
        C = self.current_colors
        f = ctk.CTkFrame(self.fee_rows_frame, fg_color=C["bg_medium"], corner_radius=10)
        f.pack(pady=4, fill="x")
        t = ctk.CTkEntry(f, placeholder_text="Fee Type (e.g. Tuition)", width=280, height=38, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
        t.pack(side="left", padx=10, pady=8)
        v_amt = self.register(self.validate_amount)
        a = ctk.CTkEntry(f, placeholder_text="Amount ₹ (per month)", width=180, height=38, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
        a.configure(validate="key", validatecommand=(v_amt, "%P"))
        a.pack(side="left", padx=10, pady=8)

        def rem():
            if len(self.fee_entries) > 1:
                f.destroy()
                self.fee_entries.remove((t, a, f))

        HoverButton(f, text="✕", width=40, default_color=C["danger"], hover_color=C["danger_hover"],
            command=rem, corner_radius=8, height=35).pack(side="right", padx=10)
        self.fee_entries.append((t, a, f))

    def pay_fees(self):
        C = self.current_colors
        try:
            sel_months = []
            for m, v in self.month_vars.items():
                if v.get() and m in self.month_checkboxes:
                    if str(self.month_checkboxes[m].cget("state")) != "disabled":
                        sel_months.append(m)

            sel_year = self.sel_year.get()
            if not sel_months:
                messagebox.showwarning("Error", "Please select at least one unpaid month!")
                return

            sel_val = self.sel_stu.get()
            if "Select Student" in sel_val or " | " not in sel_val:
                messagebox.showwarning("Error", "Please select a student!")
                return

            s_info = sel_val.split(" | ")
            sid = s_info[0].strip()
            sname = s_info[1].strip()
            father = s_info[2].replace("F: ", "").strip()
            sclass = s_info[3].replace("Class: ", "").strip()
            pmode = self.mode_var.get()
            date_now = datetime.now().strftime("%d-%m-%Y %H:%M")
            num_months = len(sel_months)
            month_str = ", ".join(sel_months)

            valid_entries = False
            for te, ae, _ in self.fee_entries:
                fee_type = te.get().strip()
                fee_amt = ae.get().strip()
                if fee_type and fee_amt:
                    try:
                        amt = float(fee_amt)
                        if amt <= 0:
                            messagebox.showwarning("Error", "Amount must be greater than 0!")
                            return
                        valid_entries = True
                    except ValueError:
                        messagebox.showwarning("Error", f"Invalid amount: {fee_amt}")
                        return

            if not valid_entries:
                messagebox.showwarning("Error", "Please enter at least one fee type and amount!")
                return

            items = []
            grand_total = 0.0
            fee_data = []

            for te, ae, _ in self.fee_entries:
                fee_type = te.get().strip()
                fee_amt = ae.get().strip()
                if fee_type and fee_amt:
                    per_month_amt = float(fee_amt)
                    desc = fee_type.upper()
                    total_for_head = per_month_amt * num_months
                    if num_months > 1:
                        receipt_desc = f"{desc} ({month_str} {sel_year}) @ ₹{per_month_amt:,.0f}/month"
                    else:
                        receipt_desc = f"{desc} ({month_str} {sel_year})"
                    items.append((receipt_desc, total_for_head))
                    grand_total += total_for_head
                    fee_data.append((desc, per_month_amt, total_for_head))

            confirm_msg = f"Student: {sname}\nClass: {sclass}\nMonths: {month_str} {sel_year} ({num_months} month(s))\nMode: {pmode}\n{'─' * 40}\n"
            for te, ae, _ in self.fee_entries:
                ft = te.get().strip()
                fa = ae.get().strip()
                if ft and fa:
                    per = float(fa)
                    tot = per * num_months
                    if num_months > 1:
                        confirm_msg += f"  {ft}: ₹{per:,.0f}/month × {num_months} = ₹{tot:,.0f}\n"
                    else:
                        confirm_msg += f"  {ft}: ₹{tot:,.0f}\n"
            confirm_msg += f"{'─' * 40}\nGRAND TOTAL: ₹{grand_total:,.0f}\n\nProceed with payment?"

            if not messagebox.askyesno("Confirm Payment", confirm_msg):
                return

            with get_db() as (conn, c):
                for desc, per_month_amt, total_amt in fee_data:
                    c.execute("""INSERT INTO fees (s_id, s_name, s_class, fee_type, amount, month, year, date, pay_mode) 
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (sid, sname, sclass, desc, total_amt, ", ".join(sel_months), sel_year, date_now, pmode))

            if items:
                self.generate_pro_receipt(sid, sname, father, sclass, items, grand_total, date_now, pmode)
                logger.info(f"Fee collected: {sname} (Roll:{sid}, Class:{sclass}) ₹{grand_total} for {month_str} {sel_year} ({num_months} months)")
                messagebox.showinfo("Success",
                    f"✅ Transaction Complete!\n\nStudent: {sname}\nMonths: {month_str}\nTotal: ₹{grand_total:,.0f}")
                self.view_collect_fee()
        except Exception as e:
            logger.error(f"Fee payment error: {e}")
            messagebox.showerror("Error", f"Payment failed:\n{str(e)}")

    # ============================================================
    # --- PDF Receipt Generation ---
    # ============================================================
    def generate_pro_receipt(self, sid, name, father, sclass, items, total, date_str, pmode):
        try:
            receipt_no = f"{sid}{datetime.now().strftime('%d%m%Y%H%M%S')}"
            filename = os.path.join(RECEIPT_DIR, f"REC_{sid}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
            pdf = canvas.Canvas(filename, pagesize=A4)
            school_name = self.school_data[0]
            school_addr = self.school_data[1]
            logo_path = self.school_data[2]

            def draw_copy(y_offset, copy_label):
                pdf.rect(1.5 * cm, y_offset, 18 * cm, 12 * cm)
                if logo_path and os.path.exists(logo_path):
                    try:
                        pdf.drawImage(logo_path, 1.8 * cm, y_offset + 10.2 * cm, width=1.8 * cm, height=1.5 * cm, mask='auto')
                    except Exception as e:
                        logger.warning(f"Logo load error: {e}")
                pdf.setFont("Helvetica-Bold", 18)
                pdf.drawCentredString(10.5 * cm, y_offset + 11 * cm, school_name)
                pdf.setFont("Helvetica", 10)
                pdf.drawCentredString(10.5 * cm, y_offset + 10.5 * cm, school_addr)
                pdf.setFont("Helvetica-Bold", 9)
                pdf.drawRightString(19 * cm, y_offset + 11.5 * cm, f"({copy_label})")
                pdf.line(1.5 * cm, y_offset + 10 * cm, 19.5 * cm, y_offset + 10 * cm)
                pdf.setFont("Helvetica-Bold", 10)
                pdf.drawString(2 * cm, y_offset + 9.3 * cm, f"Receipt No: #{receipt_no}")
                pdf.drawRightString(19 * cm, y_offset + 9.3 * cm, f"Date: {date_str}")
                pdf.setFont("Helvetica", 11)
                pdf.drawString(2 * cm, y_offset + 8.5 * cm, f"Student: {name.upper()} (Roll: {sid})")
                pdf.drawString(2 * cm, y_offset + 7.9 * cm, f"Father: {father}")
                pdf.drawString(11 * cm, y_offset + 7.9 * cm, f"Class: {sclass}")
                pdf.setFillColorRGB(0.9, 0.9, 0.9)
                pdf.rect(2 * cm, y_offset + 6.8 * cm, 17 * cm, 0.6 * cm, fill=1)
                pdf.setFillColorRGB(0, 0, 0)
                pdf.setFont("Helvetica-Bold", 10)
                pdf.drawString(2.2 * cm, y_offset + 7 * cm, "S.No")
                pdf.drawString(3.2 * cm, y_offset + 7 * cm, "Fee Description")
                pdf.drawRightString(18.8 * cm, y_offset + 7 * cm, "Amount (₹)")
                pdf.setFont("Helvetica", 10)
                item_y = y_offset + 6.3 * cm
                min_y = y_offset + 3 * cm
                for idx, (head, val) in enumerate(items, 1):
                    if item_y < min_y:
                        pdf.drawString(2.2 * cm, item_y, "... (see attached)")
                        break
                    pdf.drawString(2.2 * cm, item_y, str(idx))
                    display_head = head[:55] + "..." if len(head) > 55 else head
                    pdf.drawString(3.2 * cm, item_y, display_head)
                    pdf.drawRightString(18.8 * cm, item_y, f"{val:,.1f}/-")
                    item_y -= 0.6 * cm
                pdf.line(2 * cm, y_offset + 2.5 * cm, 19 * cm, y_offset + 2.5 * cm)
                pdf.setFont("Helvetica-Bold", 12)
                pdf.drawString(2.2 * cm, y_offset + 1.8 * cm, "GRAND TOTAL:")
                pdf.drawRightString(18.8 * cm, y_offset + 1.8 * cm, f"Rs. {total:,.1f}/-")
                pdf.setFont("Helvetica-Oblique", 9)
                pdf.drawString(2.2 * cm, y_offset + 1 * cm, f"Payment Mode: {pmode}")
                pdf.setFont("Helvetica-Bold", 10)
                pdf.drawRightString(18.5 * cm, y_offset + 0.5 * cm, "Authorized Signatory")

            draw_copy(15.5 * cm, "Student Copy")
            pdf.setDash(3, 3)
            pdf.line(0, 14.8 * cm, 21 * cm, 14.8 * cm)
            pdf.setDash(1, 0)
            draw_copy(1.5 * cm, "Office Copy")
            pdf.save()
            logger.info(f"Receipt generated: {filename}")
            open_file_cross_platform(filename)
        except Exception as e:
            logger.error(f"Receipt generation error: {e}")
            messagebox.showerror("Error", f"Receipt generation failed:\n{str(e)}")

    # ============================================================
    # --- Records & Dues ---
    # ============================================================
    def view_records(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors
        dd_hover = C["bg_light"] if self.app_mode == "light" else C["sidebar_btn_hover"]

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="📋 Financial Reports", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="View paid/unpaid records • Double-click for history & reprint",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 15))

        filter_card = self._make_card(self.main_view, glow_color=C["primary"], fg_color=C["bg_card"], corner_radius=15)
        filter_card.pack(fill="x", padx=25, pady=5)
        filter_f = ctk.CTkFrame(filter_card, fg_color="transparent")
        filter_f.pack(pady=15, padx=20)

        cur_month = datetime.now().strftime("%B")
        ctk.CTkLabel(filter_f, text="📅 Month:", font=("Arial", 13, "bold"),
            text_color=C["text_secondary"]).pack(side="left", padx=5)
        self.status_month = ctk.CTkComboBox(filter_f, values=self.months, width=140, height=38, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], button_color=C["primary"],
            button_hover_color=C["primary_hover"], dropdown_fg_color=C["bg_card"],
            dropdown_hover_color=dd_hover, text_color=C["text_primary"])
        self.status_month.set(cur_month)
        self.status_month.pack(side="left", padx=5)

        ctk.CTkLabel(filter_f, text="📆 Year:", font=("Arial", 13, "bold"),
            text_color=C["text_secondary"]).pack(side="left", padx=(15, 5))
        self.status_year = ctk.CTkComboBox(filter_f, values=self.years, width=110, height=38, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], button_color=C["primary"],
            button_hover_color=C["primary_hover"], dropdown_fg_color=C["bg_card"],
            dropdown_hover_color=dd_hover, text_color=C["text_primary"])
        self.status_year.set(str(datetime.now().year))
        self.status_year.pack(side="left", padx=5)

        HoverButton(filter_f, text="✅ View Paid", default_color=C["success"], hover_color=C["success_hover"],
            command=lambda: self.load_status_table("PAID"), height=40, width=130,
            font=("Arial", 13, "bold"), corner_radius=10).pack(side="left", padx=8)
        HoverButton(filter_f, text="⏳ View Pending", default_color=C["warning"], hover_color=C["warning_hover"],
            command=lambda: self.load_status_table("UNPAID"), height=40, width=140,
            font=("Arial", 13, "bold"), corner_radius=10).pack(side="left", padx=8)

        self.record_count_label = ctk.CTkLabel(self.main_view, text="", font=("Arial", 12), text_color=C["text_muted"])
        self.record_count_label.pack(anchor="w", padx=30)

        tree_card = ctk.CTkFrame(self.main_view, fg_color=C["bg_card"], corner_radius=15)
        tree_card.pack(fill="both", expand=True, padx=25, pady=10)
        self.res_tree_f = ctk.CTkFrame(tree_card, fg_color="transparent")
        self.res_tree_f.pack(fill="both", expand=True, padx=10, pady=10)

        style = ttk.Style()
        style.theme_use("clam")
        if self.app_mode == "light":
            tree_bg, tree_fg, tree_field_bg = "#f8fafc", "#1e293b", "#f8fafc"
            tree_heading_bg, tree_heading_fg = "#e2e8f0", "#1e293b"
            tree_sel_bg, tree_sel_fg = "#4f46e5", "white"
            tree_heading_active = "#cbd5e1"
        else:
            tree_bg, tree_fg, tree_field_bg = C["bg_medium"], C["text_primary"], C["bg_medium"]
            tree_heading_bg, tree_heading_fg = C["bg_light"], C["text_primary"]
            tree_sel_bg, tree_sel_fg = C["primary"], "white"
            tree_heading_active = C["sidebar_btn_hover"]
        style.configure("Premium.Treeview", background=tree_bg, foreground=tree_fg,
            fieldbackground=tree_field_bg, rowheight=35, font=("Arial", 11), borderwidth=0)
        style.configure("Premium.Treeview.Heading", background=tree_heading_bg, foreground=tree_heading_fg,
            font=("Arial", 12, "bold"), borderwidth=0, relief="flat")
        style.map("Premium.Treeview", background=[("selected", tree_sel_bg)], foreground=[("selected", tree_sel_fg)])
        style.map("Premium.Treeview.Heading", background=[("active", tree_heading_active)])

        self.tree_cols = ("Roll", "Name", "Class", "Father", "Status")
        self.tree = ttk.Treeview(self.res_tree_f, columns=self.tree_cols, show="headings", style="Premium.Treeview")
        rec_scrollbar = ttk.Scrollbar(self.res_tree_f, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=rec_scrollbar.set)
        rec_scrollbar.pack(side="right", fill="y")
        col_widths = {"Roll": 80, "Name": 200, "Class": 80, "Father": 180, "Status": 100}
        for c in self.tree_cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=col_widths.get(c, 120))
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", self.show_reprint_history)

        btn_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        btn_f.pack(pady=12)
        HoverButton(btn_f, text="📥 Download Paid (Excel)", command=lambda: self.export_records("PAID"),
            default_color=C["success"], hover_color=C["success_hover"],
            font=("Arial", 13, "bold"), height=42, width=220, corner_radius=12).pack(side="left", padx=10)
        HoverButton(btn_f, text="📥 Download Pending (Excel)", command=lambda: self.export_records("UNPAID"),
            default_color=C["warning"], hover_color=C["warning_hover"],
            font=("Arial", 13, "bold"), height=42, width=240, corner_radius=12).pack(side="left", padx=10)

    def load_status_table(self, status_type):
        for row in self.tree.get_children():
            self.tree.delete(row)
        month = self.status_month.get()
        year = self.status_year.get()
        try:
            with get_db() as (conn, c):
                search_term = f"%{month}%"
                if status_type == "PAID":
                    c.execute("""SELECT roll_no, name, s_class, father FROM students 
                           WHERE (roll_no, s_class) IN (SELECT s_id, s_class FROM fees WHERE month LIKE ? AND year = ?)
                           ORDER BY s_class, roll_no""", (search_term, year))
                else:
                    c.execute("""SELECT roll_no, name, s_class, father FROM students 
                           WHERE (roll_no, s_class) NOT IN (SELECT s_id, s_class FROM fees WHERE month LIKE ? AND year = ?)
                           ORDER BY s_class, roll_no""", (search_term, year))
                rows = c.fetchall()
                for r in rows:
                    self.tree.insert("", "end", values=(*r, status_type))
                if hasattr(self, 'record_count_label'):
                    self.record_count_label.configure(text=f"📊 Found: {len(rows)} students ({status_type}) for {month} {year}")
        except Exception as e:
            logger.error(f"Status table error: {e}")
            messagebox.showerror("Error", f"Failed to load records: {e}")

    def show_reprint_history(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        C = self.current_colors
        item = self.tree.item(sel[0])['values']
        sid, sname, sclass = item[0], item[1], item[2]

        hist_win = ctk.CTkToplevel(self)
        hist_win.title(f"Payment History - {sname}")
        hist_win.geometry("780x580")
        hist_win.attributes("-topmost", True)
        hist_win.grab_set()
        hist_win.configure(fg_color=C["bg_dark"])

        header_card = ctk.CTkFrame(hist_win, fg_color=C["bg_card"], corner_radius=15)
        header_card.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkFrame(header_card, height=3, fg_color=C["info"], corner_radius=0).pack(fill="x", padx=15, pady=(15, 5))
        ctk.CTkLabel(header_card, text=f"📜 Payment History: {sname}", font=("Arial", 18, "bold"),
            text_color=C["text_accent"]).pack(pady=(5, 3))
        ctk.CTkLabel(header_card, text=f"Roll: {sid} | Class: {sclass}", font=("Arial", 12),
            text_color=C["text_muted"]).pack(pady=(0, 15))

        scroll_f = ctk.CTkScrollableFrame(hist_win, width=720, height=400, fg_color=C["bg_medium"], corner_radius=15,
            scrollbar_button_color=C["scrollbar"], scrollbar_button_hover_color=C["scrollbar_hover"])
        scroll_f.pack(pady=10, padx=15, fill="both", expand=True)

        try:
            with get_db() as (conn, c):
                c.execute("""SELECT date, SUM(amount), pay_mode, 
                              GROUP_CONCAT(fee_type || ' (' || month || ' ' || year || ')', ', ')
                       FROM fees WHERE s_id=? AND s_class=? GROUP BY date ORDER BY id DESC""", (sid, sclass))
                history = c.fetchall()

            if not history:
                ctk.CTkLabel(scroll_f, text="📭 No payment records found.", font=("Arial", 16),
                    text_color=C["warning"]).pack(pady=30)
                return

            total_all_time = sum(h[1] for h in history if h[1])
            total_card = ctk.CTkFrame(scroll_f, fg_color=C["card_green"], corner_radius=12)
            total_card.pack(fill="x", pady=(5, 15), padx=10)
            ctk.CTkLabel(total_card, text=f"💰 Total Paid (All Time): ₹{total_all_time:,.1f}",
                font=("Arial", 16, "bold"), text_color=C["success"]).pack(pady=12)

            for date_val, total, pmode, details in history:
                row = ctk.CTkFrame(scroll_f, fg_color=C["bg_card"], corner_radius=10,
                    border_width=1, border_color=C["border"])
                row.pack(fill="x", pady=4, padx=10)
                info_f = ctk.CTkFrame(row, fg_color="transparent")
                info_f.pack(side="left", fill="x", expand=True, padx=15, pady=12)
                ctk.CTkLabel(info_f, text=f"📅 {date_val}", font=("Arial", 13, "bold"),
                    text_color=C["text_primary"]).pack(anchor="w")
                ctk.CTkLabel(info_f, text=f"💰 ₹{total:,.1f} • 💳 {pmode}", font=("Arial", 12),
                    text_color=C["text_secondary"]).pack(anchor="w")
                HoverButton(row, text="🖨️ Reprint", width=110, default_color=C["info"], hover_color=C["info_hover"],
                    corner_radius=10, height=36, font=("Arial", 12, "bold"),
                    command=lambda d=date_val: self.reprint_specific_date(sid, sclass, d)).pack(side="right", padx=15, pady=8)
        except Exception as e:
            logger.error(f"History load error: {e}")
            ctk.CTkLabel(scroll_f, text=f"❌ Error loading history: {e}", text_color=C["danger"]).pack(pady=20)

    def reprint_specific_date(self, sid, sclass, date_str):
        try:
            with get_db() as (conn, c):
                c.execute("SELECT name, father FROM students WHERE roll_no=? AND s_class=?", (sid, sclass))
                s_info = c.fetchone()
                if not s_info:
                    messagebox.showwarning("Error", "Student not found!")
                    return
                sname, father = s_info
                c.execute("""SELECT fee_type, amount, month, year, pay_mode FROM fees WHERE s_id=? AND s_class=? AND date=?""",
                    (sid, sclass, date_str))
                recs = c.fetchall()
            if recs:
                items = [(f"{r[0]} ({r[2]} {r[3]})", r[1]) for r in recs]
                total = sum(r[1] for r in recs)
                pmode = recs[0][4]
                self.generate_pro_receipt(sid, sname, father, sclass, items, total, date_str, pmode)
                logger.info(f"Receipt reprinted: {sname}, Date: {date_str}")
            else:
                messagebox.showinfo("Info", "No records found for this date.")
        except Exception as e:
            logger.error(f"Reprint error: {e}")
            messagebox.showerror("Error", f"Reprint failed: {str(e)}")

    def export_records(self, mode="PAID"):
        C = self.current_colors
        dd_hover = C["bg_light"] if self.app_mode == "light" else C["sidebar_btn_hover"]
        month_name = self.status_month.get()
        year = self.status_year.get()

        class_win = ctk.CTkToplevel(self)
        class_win.title("Export Settings")
        class_win.geometry("380x300")
        class_win.attributes("-topmost", True)
        class_win.grab_set()
        class_win.configure(fg_color=C["bg_dark"])

        card = ctk.CTkFrame(class_win, fg_color=C["bg_card"], corner_radius=15)
        card.pack(fill="both", expand=True, padx=15, pady=15)
        ctk.CTkFrame(card, height=3, fg_color=C["success"] if mode == "PAID" else C["warning"], corner_radius=0).pack(fill="x", padx=15, pady=(15, 5))
        ctk.CTkLabel(card, text="📥 Export Settings", font=("Arial", 18, "bold"), text_color=C["text_primary"]).pack(pady=(10, 15))
        ctk.CTkLabel(card, text="Select Class to Export:", font=("Arial", 13), text_color=C["text_secondary"]).pack()

        try:
            with get_db() as (conn, c):
                c.execute("SELECT DISTINCT s_class FROM students ORDER BY s_class")
                available_classes = [r[0] for r in c.fetchall()]
        except Exception:
            available_classes = []
        available_classes.insert(0, "All Classes")

        sel_class = ctk.CTkComboBox(card, values=available_classes, width=220, height=38, corner_radius=10,
            fg_color=C["input_bg"], border_color=C["input_border"], button_color=C["primary"],
            button_hover_color=C["primary_hover"], dropdown_fg_color=C["bg_card"],
            dropdown_hover_color=dd_hover, text_color=C["text_primary"])
        sel_class.set("All Classes")
        sel_class.pack(pady=15)

        def start_export():
            target_class = sel_class.get()
            class_win.destroy()
            default_name = f"{mode}_{target_class.replace(' ', '_')}_{month_name}_{year}.xlsx"
            file_path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")], initialfile=default_name)
            if not file_path:
                return
            try:
                with get_db() as (conn, c):
                    current_month_idx = self.months.index(month_name) + 1
                    if mode == "PAID":
                        query = """SELECT s_id AS 'Roll No', s_name AS 'Student Name', s_class AS 'Class', 
                                GROUP_CONCAT(DISTINCT month) AS 'Months Paid', SUM(amount) AS 'Total Amount Paid', 
                                pay_mode AS 'Payment Mode', MAX(date) AS 'Last Payment Date' 
                            FROM fees WHERE year = ? GROUP BY s_id, s_class 
                            HAVING instr(GROUP_CONCAT(month), ?) > 0"""
                        df = pd.read_sql_query(query, conn, params=(year, month_name))
                        if target_class != "All Classes":
                            df = df[df['Class'] == target_class]
                    else:
                        if target_class != "All Classes":
                            df_students = pd.read_sql_query("SELECT roll_no, name, s_class, father, phone FROM students WHERE s_class = ?", conn, params=(target_class,))
                        else:
                            df_students = pd.read_sql_query("SELECT roll_no, name, s_class, father, phone FROM students", conn)
                        unpaid_data = []
                        for _, student in df_students.iterrows():
                            s_id = student['roll_no']
                            s_name = student['name']
                            s_class = student['s_class']
                            c.execute("SELECT month FROM fees WHERE s_id=? AND s_class=? AND year=?", (s_id, s_class, year))
                            rows = c.fetchall()
                            paid_months = []
                            for row in rows:
                                paid_months.extend([m.strip() for m in row[0].split(',')])
                            pending = []
                            for i in range(current_month_idx):
                                m = self.months[i]
                                if m not in paid_months:
                                    pending.append(m)
                            if month_name in pending:
                                unpaid_data.append({'Roll No': s_id, 'Student Name': s_name, 'Class': s_class,
                                    'Father Name': student['father'], 'Contact': student['phone'],
                                    'Pending Months': ", ".join(pending)})
                        df = pd.DataFrame(unpaid_data)

                if df.empty:
                    messagebox.showinfo("Info", "No matching records found.")
                    return

                with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=False, sheet_name='Fees Report')
                    worksheet = writer.sheets['Fees Report']
                    for i, col in enumerate(df.columns):
                        max_len = max(df[col].astype(str).str.len().max(), len(col)) + 3
                        worksheet.set_column(i, i, min(max_len, 50))
                    header_format = writer.book.add_format({'bold': True, 'bg_color': '#4472C4', 'font_color': 'white', 'border': 1})
                    for col_num, value in enumerate(df.columns.values):
                        worksheet.write(0, col_num, value, header_format)

                logger.info(f"Export success: {mode} for {target_class}, {month_name} {year}")
                messagebox.showinfo("Success", f"✅ Report saved!\n{len(df)} records exported for {target_class}")
                open_file_cross_platform(os.path.dirname(file_path))
            except Exception as e:
                logger.error(f"Export error: {e}")
                messagebox.showerror("Error", f"Export failed:\n{str(e)}")

        HoverButton(card, text="📥 Download Now", command=start_export, default_color=C["success"],
            hover_color=C["success_hover"], width=200, height=42, font=("Arial", 14, "bold"), corner_radius=12).pack(pady=15)

    # ============================================================
    # --- Settings ---
    # ============================================================
    def view_settings(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="⚙️ System Settings", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="Configure school information, password, and logo",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 15))

        info_card = self._make_card(self.main_view, glow_color=C["info"], fg_color=C["bg_card"], corner_radius=18)
        info_card.pack(pady=8, padx=40, fill="x")
        ctk.CTkFrame(info_card, height=3, fg_color=C["info"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(info_card, text="🏫 School Information", font=("Arial", 17, "bold"),
            text_color=C["text_accent"]).pack(pady=(5, 10), padx=25, anchor="w")

        fields = ["School Name", "Address"]
        self.set_inputs = {}
        for i, f in enumerate(fields):
            ctk.CTkLabel(info_card, text=f, font=("Arial", 13, "bold"),
                text_color=C["text_secondary"]).pack(pady=(8, 2), padx=25, anchor="w")
            e = ctk.CTkEntry(info_card, width=500, height=40, corner_radius=10,
                fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
            e.insert(0, self.school_data[i])
            e.pack(pady=(0, 5), padx=25, anchor="w")
            self.set_inputs[f] = e
        ctk.CTkLabel(info_card, text="").pack(pady=5)

        pass_card = self._make_card(self.main_view, glow_color=C["warning"], fg_color=C["bg_card"], corner_radius=18)
        pass_card.pack(pady=8, padx=40, fill="x")
        ctk.CTkFrame(pass_card, height=3, fg_color=C["warning"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(pass_card, text="🔐 Change Admin Password", font=("Arial", 17, "bold"),
            text_color=C["warning"]).pack(pady=(5, 10), padx=25, anchor="w")

        pass_fields = [("Old Password:", "old"), ("New Password:", "new"), ("Confirm Password:", "confirm")]
        self.pass_entries = {}
        for label, key in pass_fields:
            ctk.CTkLabel(pass_card, text=label, font=("Arial", 12),
                text_color=C["text_secondary"]).pack(padx=25, anchor="w", pady=(5, 2))
            e = ctk.CTkEntry(pass_card, width=320, show="●", height=38, corner_radius=10,
                fg_color=C["input_bg"], border_color=C["input_border"], text_color=C["text_primary"])
            e.pack(pady=(0, 5), padx=25, anchor="w")
            self.pass_entries[key] = e
        ctk.CTkLabel(pass_card, text="").pack(pady=5)

        logo_card = self._make_card(self.main_view, glow_color=C["secondary"], fg_color=C["bg_card"], corner_radius=18)
        logo_card.pack(pady=8, padx=40, fill="x")
        ctk.CTkFrame(logo_card, height=3, fg_color=C["secondary"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(logo_card, text="🖼️ School Logo", font=("Arial", 17, "bold"),
            text_color=C["text_accent"]).pack(pady=(5, 5), padx=25, anchor="w")

        logo_text = self.school_data[2] if self.school_data[2] else "No Logo Selected"
        logo_path_label = ctk.CTkLabel(logo_card, text=logo_text, font=("Arial", 11), text_color=C["text_muted"])
        logo_path_label.pack(padx=25, anchor="w")

        def pick_logo():
            f = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
            if f:
                ext = os.path.splitext(f)[1]
                target = os.path.join(LOGO_DIR, f"logo{ext}")
                shutil.copy(f, target)
                self.school_data[2] = target
                logo_path_label.configure(text=target)

        add_btn_bg = C["sidebar_btn"] if self.app_mode == "dark" else C["bg_light"]
        add_btn_hover = C["sidebar_btn_hover"] if self.app_mode == "dark" else C["border"]
        HoverButton(logo_card, text="📂 Upload New Logo", command=pick_logo, width=180,
            default_color=add_btn_bg, hover_color=add_btn_hover,
            corner_radius=10, height=36, font=("Arial", 12)).pack(pady=(8, 15), padx=25, anchor="w")

        def save_settings():
            name = self.set_inputs["School Name"].get().strip()
            addr = self.set_inputs["Address"].get().strip()
            old_p = self.pass_entries["old"].get()
            new_p = self.pass_entries["new"].get()
            confirm_p = self.pass_entries["confirm"].get()
            if not name:
                messagebox.showwarning("Error", "School name cannot be empty!")
                return
            final_pass = self.school_data[3]
            if old_p or new_p:
                if old_p != self.school_data[3]:
                    messagebox.showerror("Error", "Old Password incorrect!")
                    return
                if len(new_p) < 4:
                    messagebox.showwarning("Error", "New password minimum 4 characters!")
                    return
                if new_p != confirm_p:
                    messagebox.showerror("Error", "New passwords don't match!")
                    return
                final_pass = new_p
            try:
                with get_db() as (conn, c):
                    c.execute("UPDATE settings SET school_name=?, address=?, logo_path=?, password=? WHERE id=1",
                        (name, addr, self.school_data[2], final_pass))
                self.load_settings()
                logger.info("Settings updated successfully")
                messagebox.showinfo("Success", "✅ Settings Updated!")
                self.view_home()
            except Exception as e:
                logger.error(f"Settings save error: {e}")
                messagebox.showerror("Error", f"Failed to save: {e}")

        HoverButton(self.main_view, text="💾 SAVE ALL CHANGES", command=save_settings, height=50, width=280,
            default_color=C["success"], hover_color=C["success_hover"],
            font=("Arial", 17, "bold"), corner_radius=14, glow=True, glow_color=C["success"]).pack(pady=25)

    # ============================================================
    # --- Backup & Restore ---
    # ============================================================
    def view_backup(self):
        for w in self.main_view.winfo_children():
            w.destroy()

        C = self.current_colors

        header_f = ctk.CTkFrame(self.main_view, fg_color="transparent")
        header_f.pack(fill="x", padx=30, pady=(25, 5))
        ctk.CTkLabel(header_f, text="💾 Backup & Restore", font=("Arial", 30, "bold"),
            text_color=C["text_primary"]).pack(side="left")
        ctk.CTkLabel(self.main_view, text="Manage your database backups and restore points",
            font=("Arial", 13), text_color=C["text_muted"]).pack(anchor="w", padx=30, pady=(0, 5))

        info_banner = ctk.CTkFrame(self.main_view, fg_color=C["card_blue"], corner_radius=12,
            border_width=1, border_color=C["info"])
        info_banner.pack(fill="x", padx=30, pady=10)
        ctk.CTkLabel(info_banner,
            text="ℹ️  Automatic backups are created every time the app starts. Last 5 backups are kept.",
            font=("Arial", 12), text_color=C["info"], wraplength=700).pack(pady=12, padx=20)

        backup_card = self._make_card(self.main_view, glow_color=C["success"], fg_color=C["bg_card"], corner_radius=18)
        backup_card.pack(fill="x", padx=40, pady=10)
        ctk.CTkFrame(backup_card, height=3, fg_color=C["success"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        backup_inner = ctk.CTkFrame(backup_card, fg_color="transparent")
        backup_inner.pack(fill="x", padx=25, pady=(5, 20))
        ctk.CTkLabel(backup_inner, text="📦 Manual Backup", font=("Arial", 17, "bold"),
            text_color=C["success"]).pack(anchor="w")
        ctk.CTkLabel(backup_inner, text="Create a manual backup of your database to a custom location",
            font=("Arial", 12), text_color=C["text_muted"]).pack(anchor="w", pady=(3, 10))

        def manual_backup():
            try:
                file_path = filedialog.asksaveasfilename(defaultextension=".db",
                    filetypes=[("Database files", "*.db")],
                    initialfile=f"school_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
                if file_path:
                    shutil.copy2(DB_PATH, file_path)
                    logger.info(f"Manual backup created: {file_path}")
                    messagebox.showinfo("Success", f"✅ Backup saved to:\n{file_path}")
            except Exception as e:
                logger.error(f"Manual backup error: {e}")
                messagebox.showerror("Error", f"Backup failed: {e}")

        HoverButton(backup_inner, text="📦 Create Backup Now", command=manual_backup,
            default_color=C["success"], hover_color=C["success_hover"],
            width=220, height=42, font=("Arial", 14, "bold"), corner_radius=12).pack(anchor="w")

        restore_card = self._make_card(self.main_view, glow_color=C["warning"], fg_color=C["bg_card"], corner_radius=18)
        restore_card.pack(fill="x", padx=40, pady=10)
        ctk.CTkFrame(restore_card, height=3, fg_color=C["warning"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        restore_inner = ctk.CTkFrame(restore_card, fg_color="transparent")
        restore_inner.pack(fill="x", padx=25, pady=(5, 20))
        ctk.CTkLabel(restore_inner, text="🔄 Restore from Backup", font=("Arial", 17, "bold"),
            text_color=C["warning"]).pack(anchor="w")

        warn_f = ctk.CTkFrame(restore_inner, fg_color=C["card_orange"], corner_radius=10,
            border_width=1, border_color=C["danger"])
        warn_f.pack(fill="x", pady=10)
        ctk.CTkLabel(warn_f, text="⚠️ WARNING: Restoring will replace ALL current data!",
            font=("Arial", 12, "bold"), text_color=C["danger"]).pack(pady=10, padx=15)

        def restore_backup():
            file_path = filedialog.askopenfilename(filetypes=[("Database files", "*.db")])
            if not file_path:
                return
            if messagebox.askyesno("⚠️ Confirm Restore",
                "This will replace ALL current data with backup data.\n\nA backup of current data will be created first.\n\nAre you sure you want to continue?"):
                try:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    pre_restore_backup = os.path.join(BACKUP_DIR, f"pre_restore_{timestamp}.db")
                    shutil.copy2(DB_PATH, pre_restore_backup)
                    shutil.copy2(file_path, DB_PATH)
                    self.load_settings()
                    logger.info(f"Database restored from: {file_path}")
                    messagebox.showinfo("Success", "✅ Database restored successfully!\nPlease restart the application.")
                    self.view_home()
                except Exception as e:
                    logger.error(f"Restore error: {e}")
                    messagebox.showerror("Error", f"Restore failed: {e}")

        HoverButton(restore_inner, text="🔄 Restore Backup", command=restore_backup,
            default_color=C["warning"], hover_color=C["warning_hover"],
            width=200, height=42, font=("Arial", 14, "bold"), corner_radius=12).pack(anchor="w")

        list_card = self._make_card(self.main_view, glow_color=C["info"], fg_color=C["bg_card"], corner_radius=18)
        list_card.pack(fill="x", padx=40, pady=10)
        ctk.CTkFrame(list_card, height=3, fg_color=C["info"], corner_radius=0).pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(list_card, text="📂 Available Backups", font=("Arial", 17, "bold"),
            text_color=C["text_accent"]).pack(pady=(5, 10), padx=25, anchor="w")

        try:
            backups = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith('.db')], reverse=True)
            if backups:
                for b in backups[:10]:
                    file_size = os.path.getsize(os.path.join(BACKUP_DIR, b))
                    size_str = f"{file_size / 1024:.1f} KB"
                    bk_row = ctk.CTkFrame(list_card, fg_color=C["bg_medium"], corner_radius=8)
                    bk_row.pack(fill="x", padx=25, pady=3)
                    ctk.CTkLabel(bk_row, text=f"  📄 {b}", font=("Arial", 12),
                        text_color=C["text_secondary"]).pack(side="left", padx=10, pady=8)
                    ctk.CTkLabel(bk_row, text=f"({size_str})", font=("Arial", 11),
                        text_color=C["text_muted"]).pack(side="right", padx=15, pady=8)
            else:
                ctk.CTkLabel(list_card, text="  📭 No backups found.", font=("Arial", 12),
                    text_color=C["text_muted"]).pack(padx=25, anchor="w", pady=5)
        except Exception:
            pass
        ctk.CTkLabel(list_card, text="").pack(pady=8)


# ============================================================
# --- Application Entry Point ---
# ============================================================
if __name__ == "__main__":
    try:
        app = SchoolApp()
        app.mainloop()
    except Exception as e:
        logger.critical(f"Application crash: {e}")
        messagebox.showerror("Critical Error", f"Application crashed:\n{str(e)}\n\nCheck logs for details.")