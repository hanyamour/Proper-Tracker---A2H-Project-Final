import sqlite3  #nyoba nyobaaaa
import os
from kivymd.app import MDApp
from kivy.lang import Builder
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton
from kivy.uix.screenmanager import ScreenManager, Screen
from kivymd.uix.screen import MDScreen 
from kivy.core.window import Window
from kivy.properties import StringProperty
from kivy.clock import mainthread
from kivy.utils import get_color_from_hex 

Window.maximize()
class SplashScreen(MDScreen):
    pass
class LoginScreen(MDScreen):
    pass
class SetNicknameScreen(MDScreen):
    pass
class DashboardScreen(MDScreen):
    pass

class Myapp(MDApp):
    dialog = None 
    
    PRIMARY_COLOR = get_color_from_hex("#4260A3")
    ACCENT_COLOR = get_color_from_hex("#FFCBDB")

    db_status = StringProperty("Memuat database...")
    user_nickname = StringProperty("Tamu")
    temp_email = StringProperty("")
    temp_password = StringProperty("")
    current_mode = StringProperty("Sign up") 
    button_text = StringProperty("Sign up") 
    link_text = StringProperty("Sudah punya akun? Login di sini") 

    def build(self):
        Builder.load_file('splash.kv') 
        Builder.load_file('login.kv')  
        Builder.load_file('setup.kv') 
        Builder.load_file('dashboard.kv') 
        
        self.theme_cls.primary_palette = "BlueGray" 
        self.theme_cls.theme_style = "Light" 
        
        self.initialize_database() 
        
        sm = ScreenManager()
        sm.add_widget(SplashScreen(name='splash')) 
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(SetNicknameScreen(name='set_nickname'))
        sm.add_widget(DashboardScreen(name='dashboard'))
        
        sm.current = 'splash'
        
        return sm
    
    @mainthread
    def update_db_status(self, message, success=True):
        self.db_status = message

    def initialize_database(self):
        try:
            db_path = 'users.db'
            self.conn = sqlite3.connect(db_path)
            self.cursor = self.conn.cursor()
            
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    nickname TEXT NOT NULL
                )
            ''')
            self.conn.commit()
            self.update_db_status(f"Database SQLite Berhasil diinisialisasi.", success=True)

        except Exception as e:
            self.update_db_status(f"ERROR: Gagal menginisialisasi database: {e}", success=False)
            print(f"ERROR: Gagal menginisialisasi database: {e}")

    def on_stop(self):
        """Menutup koneksi database saat aplikasi dimatikan."""
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()
            print("INFO: Koneksi database ditutup.")

    def handle_auth(self, email, password):
        """Mengarah ke fungsi register atau login tergantung mode saat ini."""
        if not self.root:
            return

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
        """Mengecek duplikasi email, lalu mengarahkan ke layar input Nickname."""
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
        """Fungsi yang dipanggil dari SetNicknameScreen untuk menyimpan data akhir."""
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
            
           
            self.user_nickname = nickname
            
            
            self.temp_email = ""
            self.temp_password = ""
            
            self.show_message("Berhasil", f"Selamat datang, {self.user_nickname}! kamu sekarang berada di Dashboard.")
            self.root.current = 'dashboard'
            
        except Exception as e:
            self.show_message("Error", f"Gagal menyimpan data akhir: {e}")
            self.root.current = 'login' 

    def login_user(self, email, password):
        """Memverifikasi user di database dan mengambil nickname."""
        try:
            self.cursor.execute(
                "SELECT nickname FROM users WHERE email = ? AND password = ?", 
                (email, password)
            )
            user_record = self.cursor.fetchone()
            
            if user_record:
                # AMBIL NICKNAME
                self.user_nickname = user_record[0] 
                self.show_message("Login Berhasil!", f"Selamat datang kembali, {self.user_nickname}.")
                self.root.current = 'dashboard'
            else:
                self.show_message("Login Gagal", "Email atau Password salah, atau akun belum terdaftar.")
        except Exception as e:
            self.show_message("Error", f"Terjadi kesalahan saat login: {e}")

    def logout(self):
        """Keluar dari dashboard dan kembali ke login screen."""
        self.user_nickname = "Tamu" 
        self.root.current = 'login'
        self.show_message("Informasi", "Anda telah berhasil Logout.")


    def show_message(self, title, text):
        """Menampilkan dialog pesan pop-up."""
        if self.dialog:
            self.dialog.dismiss()
            
        TEXT_COLOR_RGB = self.PRIMARY_COLOR
        custom_content = MDLabel(
            text=text,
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
        
if __name__ == '__main__':
    Myapp().run()