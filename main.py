# main.py

import sqlite3
import os
from kivymd.app import MDApp
from kivy.lang import Builder
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import ScreenManager, Screen
from kivymd.uix.screen import MDScreen 
from kivy.core.window import Window
from kivy.properties import StringProperty
from kivy.properties import ListProperty
from kivy.clock import mainthread
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, Rectangle, Line
from kivy.core.text import Label as CoreLabel


# IMPOR DARI FILE LAIN 
from calendar_view import CalendarView 
from history_view import HistoryView
from datetime import datetime

Window.maximize()


class SplashScreen(MDScreen):
    pass
class LoginScreen(MDScreen):
    pass
class SetNicknameScreen(MDScreen):
    pass
class Homepage(MDScreen):
    pass

class Myapp(MDApp):
    dialog = None
    current_user_id = None
    pm = None
    
    PRIMARY_COLOR = ListProperty(get_color_from_hex("#4260A3"))
    ACCENT_COLOR = ListProperty(get_color_from_hex("#FFCBDB"))

    db_status = StringProperty("Memuat database...")
    user_nickname = StringProperty("Tamu")
    temp_email = StringProperty("")
    temp_password = StringProperty("")
    current_mode = StringProperty("Sign up") 
    button_text = StringProperty("Sign up") 
    link_text = StringProperty("Sudah punya akun? Sign in di sini")
    cycle_text = StringProperty("Rata-rata siklus: -")
    mens_text = StringProperty("Rata-rata durasi mens: -") 

    def build(self):
        Builder.load_file('splash.kv') 
        Builder.load_file('login.kv')  
        Builder.load_file('setup.kv') 
        Builder.load_file('Homepage.kv') 
        
        self.theme_cls.primary_palette = "BlueGray" 
        self.theme_cls.theme_style = "Light" 
        
        self.initialize_database() 
        
        sm = ScreenManager()
        sm.add_widget(SplashScreen(name='splash')) 
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(SetNicknameScreen(name='set_nickname'))
        sm.add_widget(Homepage(name='Homepage')) 

        sm.current = 'splash'
        
        return sm


    # BERPINDAH TAB 
    def go_to_history_tab(self):
        
        home = self.root.get_screen("Homepage")
        home.ids.history_view.load_history()
                
    def goto_stats_tab(self):
        home = self.root.get_screen("Homepage")
        home.ids.bottom_nav.switch_tab("stats")
        self.update_cycle_chart()

    def go_to_calendar_tab(self):
        """Berpindah ke tab 'Dashboard' (screen 1) di Homepage."""
        homepage_screen = self.root.get_screen('Homepage')
        if 'bottom_nav' in homepage_screen.ids:
            homepage_screen.ids.bottom_nav.switch_tab('screen 1')

    
    def show_info_image(self, source_path, title="Info Siklus"):
        """Tampilkan popup berisi gambar info (jpg/png)."""
        img = Image(source=source_path, allow_stretch=True, keep_ratio=True)
        popup = Popup(
            title=title,
            content=img,
            size_hint=(0.9, 0.9),
        )
        popup.open()

    
    def debug_print_user(self):
        print("current_user_id =", self.current_user_id)

    @mainthread
    def update_db_status(self, message, success=True):
        self.db_status = message

    def initialize_database(self):
        try:
            db_path = "users.db"
            self.conn = sqlite3.connect(db_path)
            self.cursor = self.conn.cursor()

            # Tabel users
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    nickname TEXT NOT NULL,
                    avg_cycle_6 INTEGER
                )
            """)

            # Tabel riwayat siklus
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date   TEXT,
                    duration_days INTEGER,
                    cycle_length INTEGER,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            
            try:
                self.cursor.execute("ALTER TABLE cycles ADD COLUMN duration_days INTEGER")
                print("INFO: Kolom 'duration_days' ditambahkan.")
            except sqlite3.OperationalError as e:
                # Kolom sudah ada, abaikan error.
                if 'duplicate column name' not in str(e):
                    raise
            
            try:
                self.cursor.execute("ALTER TABLE cycles ADD COLUMN cycle_length INTEGER")
                print("INFO: Kolom 'cycle_length' ditambahkan.")
            except sqlite3.OperationalError as e:
                if 'duplicate column name' not in str(e):
                    raise
            # -----------------------------------------------------

            self.conn.commit()

            self.conn.commit()
            self.update_db_status("Database SQLite berhasil diinisialisasi.", success=True)
        except Exception as e:
            self.update_db_status(f"ERROR: Gagal menginisialisasi database: {e}", success=False)
            print(f"ERROR: Gagal menginisialisasi database: {e}")


    def on_stop(self):
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()
            print("INFO: Koneksi database ditutup.")

    def handle_auth(self, email, password):
        if not self.root: return
        email = email.strip()
        password = password.strip()
        
        if not email or not password:
            self.show_message("Gagal", "Email dan Password tidak boleh kosong.")
            return
            
        self.temp_email = email
        self.temp_password = password
        
        if self.current_mode == "Sign up":
            self.register_user(email, password)
        else: 
            self.login_user(email, password)

    def switch_mode(self):
        if not self.root: return
        
        if self.current_mode == "Sign up":
            self.current_mode = "Login"
            self.button_text = "Login"
            self.link_text = "Belum punya akun? Daftar di sini"
        else:
            self.current_mode = "Sign up"
            self.button_text = "Sign up"
            self.link_text = "Sudah punya akun? Login di sini"
        
        if 'login' in self.root.screen_names:
            login_screen = self.root.get_screen('login')
            login_screen.ids.email_input.text = ""
            login_screen.ids.password_input.text = ""

    def register_user(self, email, password):
        try:
            self.cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
            if self.cursor.fetchone():
                self.show_message("Gagal", "Email ini sudah terdaftar. Silakan Login atau gunakan email lain.")
                return

            self.show_message("Langkah Selanjutnya", "Pendaftaran berhasil, silakan tentukan nama panggilanmu girls.")
            self.root.current = 'set_nickname'
            
        except Exception as e:
            self.show_message("Error", f"Terjadi kesalahan database: {e}")

    def save_nickname(self, nickname):
        nickname = nickname.strip()
        if len(nickname) < 3:
            self.show_message("Gagal", "Nama panggilan harus minimal 3 karakter.")
            return

        try:
            self.cursor.execute(
                "INSERT INTO users (email, password, nickname) VALUES (?, ?, ?)",
                (self.temp_email, self.temp_password, nickname)
            )
            self.conn.commit()
            self.cursor.execute(
                "SELECT id, nickname FROM users WHERE email = ?",
                (self.temp_email,)
            )
            row = self.cursor.fetchone()
            self.current_user_id = row[0]
            self.user_nickname = row[1]

            self.temp_email = ""
            self.temp_password = ""
            
            

            self.update_avg_cycle_6()

            self.show_message("Berhasil", f"Selamat datang, {self.user_nickname}! Kamu sekarang berada di Dashboard.")
            self.root.current = "Homepage"
        except Exception as e:
            self.show_message("Error", f"Gagal menyimpan data akhir: {e}")
            self.root.current = "login"
 

    def login_user(self, email, password):
        try:
            self.cursor.execute(
                "SELECT id, nickname FROM users WHERE email = ? AND password = ?",
                (email, password)
            )
            user_record = self.cursor.fetchone()
            if user_record:
                self.current_user_id = user_record[0]
                self.user_nickname = user_record[1]
                self.show_message("Login Berhasil!", f"Selamat datang kembali, {self.user_nickname}.")
                self.root.current = "Homepage"
                
                # --- PERBAIKAN KRITIS ---
                     
                self.update_avg_cycle_6()     # Hitung rata-rata
                self.update_cycle_chart()
                
                home = self.root.get_screen("Homepage")
                calendar_view = home.ids.get("calendar_view")
                if calendar_view:
                    print("DEBUG: rebuild calendar after login")
                    calendar_view.build_calendar()



                # -------------------------
            else:
                self.show_message("Login Gagal", "Email atau Password salah, atau akun belum terdaftar.")
        except Exception as e:
            self.show_message("Error", f"Terjadi kesalahan saat login: {e}")

    def compute_cycle_stats(self):
        """Hitung rata-rata panjang siklus & rata-rata durasi mens 6 siklus terakhir."""
        if not self.current_user_id:
            return None, None

        self.cursor.execute("""
            SELECT duration_days, cycle_length
            FROM cycles
            WHERE user_id = ? AND cycle_length IS NOT NULL
            ORDER BY start_date DESC
            LIMIT 6
        """, (self.current_user_id,))
        rows = self.cursor.fetchall()
        if not rows:
            return None, None

        mens_list = []
        cycle_list = []
        for dur, cyc in rows:
            if cyc is not None:
                cycle_list.append(cyc)
            if dur is not None:
                mens_list.append(dur)

        avg_cycle = sum(cycle_list) / len(cycle_list) if cycle_list else None
        avg_mens = sum(mens_list) / len(mens_list) if mens_list else None
        return avg_cycle, avg_mens
    
    def check_istihadah(self, mens_days, cycle_len):
        """
        Tampilkan peringatan istihadah sesuai kriteria fiqih sederhana:
        - Haid > 15 hari
        - Panjang siklus < 15 hari
        - Haid < 1 hari (durasi kurang dari 24 jam dianggap < 1 hari kalender)
        """
        if mens_days is None and cycle_len is None:
            return

        msg = None
        if mens_days is not None and mens_days > 15:
            msg = "[color=420d09][size=35]kamu haid lebih dari 15 hari\nsegera mandi wajib dan segerakan beribadah[/size][/color]"
        elif cycle_len is not None and cycle_len < 15:
            msg = "[color=420d09][size=35]siklus kamu kurang dari 15 hari\nsegera bersihkan dan tetap wajib beribadah[/size][/color]"
        elif mens_days is not None and mens_days < 1:
            msg = "[color=420d09][size=35]kamu haid kurang dari sehari\nsegera bersihkan dan tetap wajib beribadah[/size][/color]"


        if msg:
            self.show_message("[color=ff0000]ISTIHADAH BLOOD DETECTED!!![/color]", msg)



    def get_last_6_cycles(self):
        """Ambil 6 siklus terakhir (durasi mens, panjang siklus, start_date)."""
        if not self.current_user_id:
            return [], [], []

        self.cursor.execute("""
            SELECT duration_days, cycle_length, start_date
            FROM cycles
            WHERE user_id = ?
            ORDER BY start_date DESC
            LIMIT 6
        """, (self.current_user_id,))
        rows = list(reversed(self.cursor.fetchall()))

        mens    = [r[0] for r in rows if r[0] is not None]
        cycles  = [r[1] for r in rows if r[1] is not None]
        starts  = [r[2] for r in rows]    # simpan semua start_date sebagai string "YYYY-MM-DD"
        return mens, cycles, starts


    def draw_multibar(self, widget, values, max_value, bar_color, labels=None):
        widget.canvas.clear()
        if not values or max_value is None or max_value <= 0:
            return None

        with widget.canvas:
            Color(1, 1, 1, 1)
            Rectangle(pos=widget.pos, size=widget.size)

            margin_x = 80
            margin_y = 40
            x0, y0 = widget.x + margin_x, widget.y + margin_y
            width = widget.width - 2 * margin_x
            height = widget.height - 2 * margin_y
            if width <= 0 or height <= 0:
                return None

            n = len(values)
            gap = width / (n * 2.0)
            bar_width = width / (n * 2.0)

            Color(0.7, 0.7, 0.7, 1)
            Line(points=[x0, y0, x0 + width, y0], width=1)

            # hitung & gambar garis rata-rata
            avg = sum(values) / len(values)
            Color(1, 0.47, 0.71, 1)
            avg_y = y0 + height * (avg / max_value)
            Line(points=[x0, avg_y, x0 + width, avg_y], width=1.4)

            for i, v in enumerate(values):
                bar_x = x0 + gap + i * (bar_width + gap)
                bar_h = height * (v / max_value)
                bar_y = y0

                Color(*bar_color)
                Rectangle(pos=(bar_x, bar_y), size=(bar_width, bar_h))

                # angka di atas batang
                label = CoreLabel(text=str(int(v)), font_size=18, color=(0, 0, 0, 1))
                label.refresh()
                tex = label.texture
                lx = bar_x + bar_width/2 - tex.width/2
                ly = bar_y + bar_h + 5
                Color(0, 0, 0, 1)
                Rectangle(texture=tex, pos=(lx, ly), size=tex.size)

                # label bulan di bawah batang
                if labels and i < len(labels):
                    month_label = CoreLabel(text=labels[i], font_size=14, color=(0, 0, 0, 1))
                    month_label.refresh()
                    t2 = month_label.texture
                    mx = bar_x + bar_width/2 - t2.width/2
                    my = y0 - t2.height - 5
                    Rectangle(texture=t2, pos=(mx, my), size=t2.size)

        return avg


    def update_cycle_chart(self, *args):
        home = self.root.get_screen("Homepage")
        canvas_top = home.ids.get("cycle_avg_canvas")
        canvas_bottom = home.ids.get("mens_avg_canvas")
        if not canvas_top or not canvas_bottom:
            print("DEBUG: canvas statistik tidak ditemukan")
            return

        mens, cycles, starts = self.get_last_6_cycles()
        print("DEBUG mens list =", mens)
        print("DEBUG cycles list =", cycles)
        print("DEBUG starts list =", starts)

        from datetime import datetime

        month_labels = []
        for s in starts:
            try:
                dt = datetime.strptime(s, "%Y-%m-%d")
                month_labels.append(dt.strftime("%b %Y"))
            except Exception:
                month_labels.append(s)

        mens_labels = []
        for i, m in enumerate(mens):
            if i < len(month_labels):
                mens_labels.append(f"{month_labels[i]} ({int(m)}h)")
            else:
                mens_labels.append(str(int(m)))

        cycle_labels = []
        for i, c in enumerate(cycles):
            if i < len(month_labels):
                cycle_labels.append(f"{month_labels[i]} ({int(c)}h)")
            else:
                cycle_labels.append(str(int(c)))

        
        # Grafik atas: durasi mens
        if mens:
            max_val = max(mens) + 2
            avg_mens = self.draw_multibar(
                canvas_top, mens, max_val,
                bar_color=(0.26, 0.38, 0.64, 1),
                labels=mens_labels,
            )
            if avg_mens is not None:
                self.mens_text = f"Rata-rata durasi mens: {int(avg_mens)} hari"
        else:
            canvas_top.canvas.clear()
            self.mens_text = "Rata-rata durasi mens: -"


        # Grafik bawah: panjang siklus
        if cycles:
            max_val2 = max(cycles) + 2
            avg_cycle = self.draw_multibar(
                canvas_bottom, cycles, max_val2,
                bar_color=(1, 0.47, 0.59, 1),
                labels=cycle_labels,
            )
            if avg_cycle is not None:
                self.cycle_text = f"Rata-rata siklus: {int(avg_cycle)} hari"
        else:
            canvas_bottom.canvas.clear()
            self.cycle_text = "Rata-rata siklus: -"

   
    def update_avg_cycle_6(self, *args):
        """Hitung rata-rata 6 siklus terakhir dari tabel cycles dan simpan ke users.avg_cycle_6."""
        if not self.current_user_id:
            return

        self.cursor.execute("""
            SELECT cycle_length
            FROM cycles
            WHERE user_id = ? AND cycle_length IS NOT NULL
            ORDER BY start_date DESC
            LIMIT 6
        """, (self.current_user_id,))
        rows = self.cursor.fetchall()
        if not rows:
            return

        values = [r[0] for r in rows if r[0] is not None]
        if not values:
            return

        avg_cycle = int(round(sum(values) / len(values)))

        self.cursor.execute(
            "UPDATE users SET avg_cycle_6 = ? WHERE id = ?",
            (avg_cycle, self.current_user_id)
        )
        self.conn.commit()

    def logout(self):
        self.user_nickname = "Tamu" 
        self.root.current = 'login'
        self.show_message("Informasi", "Anda telah berhasil Logout.")


    def show_message(self, title, text):
        if self.dialog:
            self.dialog.dismiss()
            
        TEXT_COLOR_RGB = self.PRIMARY_COLOR
        custom_content = MDLabel(
            text=text,
            markup=True,
            theme_text_color="Custom" ,
            text_color=TEXT_COLOR_RGB,
            halign="center"
            )
        
        close_button = MDFlatButton(
            text="OK",
            on_release=lambda x: self.dialog.dismiss(),
            text_color=self.PRIMARY_COLOR
        )
        
        self.dialog = MDDialog(
            title=title,
            text=text,
            md_bg_color=self.ACCENT_COLOR,
            buttons=[close_button]
        )
        self.dialog.open()
    
    # main.py (Tambahkan di class Myapp)

    def update_cycle_lengths(self):
        """Menghitung ulang semua cycle_length setelah penambahan/penghapusan."""
        if not self.current_user_id:
            return
            
        # 1. Ambil semua siklus diurutkan dari yang paling lama
        self.cursor.execute(
            """
            SELECT id, start_date
            FROM cycles
            WHERE user_id = ?
            ORDER BY start_date ASC
            """,
            (self.current_user_id,),
        )
        all_cycles = self.cursor.fetchall() 
        
        # 2. Reset semua cycle_length terlebih dahulu
        self.cursor.execute(
            """
            UPDATE cycles SET cycle_length = NULL WHERE user_id = ?
            """, (self.current_user_id,)
        )

        # 3. Iterasi untuk menghitung cycle_length (Start N+1 - Start N)
        for i in range(len(all_cycles) - 1): # Berhenti di periode kedua terakhir
            current_id = all_cycles[i][0]
            current_start_dt = datetime.strptime(all_cycles[i][1], "%Y-%m-%d").date()
            next_start_dt = datetime.strptime(all_cycles[i+1][1], "%Y-%m-%d").date()
            
            cycle_length = (next_start_dt - current_start_dt).days

            self.cursor.execute(
                """
                UPDATE cycles
                SET cycle_length = ?
                WHERE id = ?
                """,
                (cycle_length, current_id),
            )
        
        self.conn.commit()
        
if __name__ == '__main__':
    Myapp().run()