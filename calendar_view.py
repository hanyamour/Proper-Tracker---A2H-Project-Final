# calendar_view.py (VERSI FINAL DENGAN PREDIKSI DB & PENANDAAN LENGKAP)
from kivy.app import App
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle
from datetime import date, datetime, timedelta
import calendar
import math 

# colors
BACKGROUND = (0.13, 0.18, 0.30, 1)
WHITE = (1, 1, 1, 1)
BLACK = (0, 0, 0, 1)
SOFT_PINK = (1, 0.78, 0.86, 1) # Untuk prediksi
HOT_PINK = (1, 0.55, 0.75, 1) # Untuk periode tercatat/aktif
TODAY_BLUE = (0.65, 0.80, 1, 1) # Untuk hari ini
PRED_BORDER = (1, 0.65, 0.85, 1)

# Atur agar kalender Python dimulai dari Minggu (Sunday=6)
calendar.setfirstweekday(calendar.SUNDAY)


class CalendarView(FloatLayout):    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        self.today = date.today()
        self.year = self.today.year
        self.month = self.today.month
        
        # Properti untuk caching data prediksi
        self._periods = [] 
        self._pred_start = None 
        self._pred_end = None 
        self._last_duration = 5 # Default durasi mens jika belum ada data

        # header
        header = BoxLayout(
            size_hint=(0.9, None),
            height=56,
            pos_hint={"center_x": 0.5, "top": 0.96},
            padding=dp(8),
        )
        with header.canvas.before:
            Color(1, 0.85, 0.92, 1)
            header.bg = RoundedRectangle(pos=header.pos, size=header.size, radius=[12])
        header.bind(pos=lambda *_: setattr(header.bg, "pos", header.pos))
        header.bind(size=lambda *_: setattr(header.bg, "size", header.size))

        btn_prev = Button(text="<", background_normal="", background_color=WHITE, color=BLACK)
        btn_prev.bind(on_press=self.prev_month)
        btn_next = Button(text=">", background_normal="", background_color=WHITE, color=BLACK)
        btn_next.bind(on_press=self.next_month)
        self.lbl_title = Label(text=self.title_text(), color=BLACK, bold=True, font_size="24sp")

        header.add_widget(btn_prev)
        header.add_widget(self.lbl_title)
        header.add_widget(btn_next)
        self.add_widget(header)

        # card
        self.card = BoxLayout(
            orientation="vertical",
            padding=dp(3),
            spacing=dp(3),
            size_hint=(0.85, 0.85),
            pos_hint={"center_x": 0.5, "top": 0.86},
        )
        with self.card.canvas.before:
            Color(*WHITE)
            self.card_bg = RoundedRectangle(pos=self.card.pos, size=self.card.size, radius=[18])
        self.card.bind(pos=lambda *_: setattr(self.card_bg, "pos", self.card.pos))
        self.card.bind(size=lambda *_: setattr(self.card_bg, "size", self.card.size))
        self.add_widget(self.card)

        # Labels Hari (S M T W T F S)
        week = GridLayout(cols=7, spacing=dp(4), size_hint_y=None, height=dp(75))
        for d in ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]:
            week.add_widget(Label(text=d, color=BLACK, bold=True, font_size=24))
        self.card.add_widget(week)

        # Grid Kalender
        self.grid = GridLayout(cols=7, spacing=dp(4), padding=[4, 4, 4, 4])
        self.card.add_widget(self.grid)

        self.build_calendar()

    def _get_app(self):
        return App.get_running_app()
    
    # --- LOGIKA PENGAMBILAN DATA DAN PREDIKSI ---
    def _get_periods_and_predict(self):
        app = self._get_app()
        if not getattr(app, "current_user_id", None):
            self._periods = []
            self._pred_start = None
            self._pred_end = None
            return 

        # 1. Ambil semua riwayat periode + data statistik
        app.cursor.execute(
            """
            SELECT start_date, end_date, duration_days, cycle_length
            FROM cycles
            WHERE user_id = ?
            ORDER BY start_date ASC
            """,
            (app.current_user_id,),
        )
        rows = app.cursor.fetchall()

        periods = []
        last_finished_start = None
        
        # 2. Proses data tercatat dan cari tanggal/durasi terakhir
        for start_str, end_str, dur, cyc_len in rows:
            start = datetime.strptime(start_str, "%Y-%m-%d").date()
            end = date.today() # Default untuk aktif/belum selesai
            
            if end_str:
                end = datetime.strptime(end_str, "%Y-%m-%d").date()
                self._last_duration = (end - start).days + 1 # Durasi mens terakhir
                last_finished_start = start # Start mens terakhir yang selesai
            
            elif dur is not None:
                # Jika duration_days ada (biasanya periode selesai), hitung end
                end = start + timedelta(days=dur - 1)
            
            periods.append((start, end))
            
        self._periods = periods
        
        # 3. Ambil rata-rata siklus dari tabel users (avg_cycle_6)
        app.cursor.execute(
            """
            SELECT avg_cycle_6
            FROM users
            WHERE id = ?
            """,
            (app.current_user_id,),
        )
        avg_cycle_row = app.cursor.fetchone()
        avg_cycle = avg_cycle_row[0] if avg_cycle_row and avg_cycle_row[0] else None
        
        # 4. Hitung Prediksi
        self._pred_start = None
        self._pred_end = None
        
        if last_finished_start and avg_cycle and self._last_duration:
            cycle_len = int(avg_cycle)
            
            self._pred_start = last_finished_start + timedelta(days=cycle_len)
            self._pred_end = self._pred_start + timedelta(days=self._last_duration - 1) 
            
            # Hanya tampilkan prediksi di masa depan
            if self._pred_end < date.today():
                 self._pred_start = None
                 self._pred_end = None
    
    # --- AKHIR LOGIKA PENGAMBILAN DATA DAN PREDIKSI ---

    def title_text(self):
        return f"{calendar.month_name[self.month]} {self.year}"

    def build_calendar(self):
        self.grid.clear_widgets()
        self.lbl_title.text = self.title_text()
        
        self._get_periods_and_predict() # Refresh data dan prediksi
        
        # Menggunakan calendar.SUNDAY, 0=Minggu, 6=Sabtu
        first, total = calendar.monthrange(self.year, self.month) 
        
        for _ in range(first):
            self.grid.add_widget(Label(text=""))
            
        for d in range(1, total + 1):
            self.grid.add_widget(self._make_day(d))

    def _make_day(self, day):
        dt = date(self.year, self.month, day)
        bg_color, txt_color, show_border = self._day_style(dt)
        btn = Button(
            text=str(day),
            background_normal="",
            background_color=bg_color,
            color=txt_color,
            size_hint_y=None,
            height=85,
            font_size=21,
        )
        # Gambar background dan border
        with btn.canvas.before:
            if show_border:
                Color(*PRED_BORDER)
                RoundedRectangle(
                    pos=(btn.x - 2, btn.y - 2),
                    size=(btn.width + 4, btn.height + 4),
                    radius=[12],
                )
            Color(*bg_color)
            btn.rect = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[12])
        btn.bind(pos=lambda inst, *_: setattr(btn.rect, "pos", inst.pos))
        btn.bind(size=lambda inst, *_: setattr(btn.rect, "size", inst.size))
        btn.bind(on_press=lambda inst: self._open_popup(dt))
        return btn

    def _day_style(self, dt: date):
        today = date.today()
        app = self._get_app()

        # 1. Default: Putih, Teks Hitam, Tanpa Border
        default_style = (WHITE, BLACK, False)

        # Jika belum login, hanya highlight hari ini
        if not getattr(app, "current_user_id", None):
            if dt == today:
                return (TODAY_BLUE, BLACK, False)
            return default_style

        periods = self._periods
        pred_start = self._pred_start
        pred_end = self._pred_end

        # 2. Cek Periode TERCATAT / AKTIF (HOT_PINK / Bold)
        is_recorded_or_active = False
        for start, end in periods:
            if start <= dt <= end:
                is_recorded_or_active = True
                break
        
        if is_recorded_or_active and dt <= today:
            # Pink Bold hanya untuk periode yang sudah lewat atau sampai hari ini
            return (HOT_PINK, WHITE, False) 
        
        # 3. Cek Hari Ini (TODAY_BLUE)
        if dt == today:
            # Jika Hari Ini adalah bagian dari periode aktif, kembalikan HOT_PINK
            if is_recorded_or_active:
                 return (HOT_PINK, WHITE, False)
            
            # Jika Hari Ini BUKAN periode tercatat, gunakan BIRU
            return (TODAY_BLUE, BLACK, False)
        
        # 4. Cek Periode PREDIKSI SIKLUS BERIKUTNYA (SOFT_PINK / Soft)
        if pred_start and pred_end:
            if pred_start <= dt <= pred_end:
                if dt > today:
                    return (SOFT_PINK, BLACK, False) 
        
        return default_style
        
    def _open_popup(self, dt: date):
        layout = BoxLayout(orientation="vertical", spacing=8, padding=12)
        b_start = Button(text="Mulai Mens", background_normal="", background_color=SOFT_PINK)
        b_finish = Button(text="Selesai Mens", background_normal="", background_color=(1, 0.6, 0.7, 1))
        b_delete = Button(text="Hapus Periode (by start)", background_normal="", background_color=(1, 0.8, 0.9, 1))
        b_close = Button(text="Tutup", background_normal="", background_color=TODAY_BLUE)
        layout.add_widget(b_start)
        layout.add_widget(b_finish)
        layout.add_widget(b_delete)
        layout.add_widget(b_close)
        pop = Popup(title=f"Tanggal {dt}", size_hint=(0.7, 0.6), content=layout)
        b_start.bind(on_press=lambda *_: self._action_start(dt, pop))
        b_finish.bind(on_press=lambda *_: self._action_finish(dt, pop))
        b_delete.bind(on_press=lambda *_: self._action_delete(dt, pop))
        b_close.bind(on_press=pop.dismiss)
        pop.open()

    def _action_start(self, dt: date, popup: Popup):
        app = self._get_app()
        if not getattr(app, "current_user_id", None):
            popup.dismiss()
            self._show_msg("Silakan login dulu.")
            return

        # TIDAK BOLEH MULAI MENS DI MASA DEPAN
        today = date.today()
        if dt > today:
            popup.dismiss()
            self._show_msg("Tanggal mulai haid tidak boleh di masa depan.")
            return

        start_str = dt.strftime("%Y-%m-%d")

        # cek periode aktif
        app.cursor.execute("""
            SELECT id, start_date FROM cycles
            WHERE user_id = ? AND end_date IS NULL
        """, (app.current_user_id,))
        row_active = app.cursor.fetchone()
        if row_active:
            active_id, active_start_str = row_active
            active_start = datetime.strptime(active_start_str, "%Y-%m-%d").date()
            # Kalau periode aktif dimulai di masa depan, anggap tidak sah dan hapus
            if active_start > today:
                app.cursor.execute("DELETE FROM cycles WHERE id = ?", (active_id,))
                app.conn.commit()
            else:
                popup.dismiss()
                self._show_msg("Masih ada periode aktif. Selesaikan dulu.")
                return

        # cegah duplikat start_date
        app.cursor.execute("""
        SELECT id FROM cycles
        WHERE user_id = ? AND start_date = ?
        """, (app.current_user_id, start_str))
        if app.cursor.fetchone():
            popup.dismiss()
            self._show_msg("Periode dengan tanggal mulai ini sudah ada.")
            return

        # BUAT RECORD BARU SAJA
        app.cursor.execute("""
        INSERT INTO cycles (user_id, start_date, end_date, duration_days, cycle_length)
        VALUES (?, ?, NULL, NULL, NULL)
        """, (app.current_user_id, start_str))
        app.conn.commit()

        popup.dismiss()
        app.update_avg_cycle_6()
        app.update_cycle_chart()
        self.build_calendar()


    def _action_finish(self, dt: date, popup: Popup):
        app = self._get_app()
        if not getattr(app, "current_user_id", None):
            popup.dismiss()
            self._show_msg("Silakan login dulu.")
            return

        end_str = dt.strftime("%Y-%m-%d")

        # 1) Cari periode aktif (end_date IS NULL)
        app.cursor.execute("""
            SELECT id, start_date FROM cycles
            WHERE user_id = ? AND end_date IS NULL
            ORDER BY start_date DESC
            LIMIT 1
        """, (app.current_user_id,))
        row = app.cursor.fetchone()
        if not row:
            popup.dismiss()
            self._show_msg("Tidak ada periode aktif yang bisa diselesaikan.")
            return

        cycle_id, start_str = row
        start_dt = datetime.strptime(start_str, "%Y-%m-%d").date()

        # 2) Validasi tanggal selesai
        if dt < start_dt:
            popup.dismiss()
            self._show_msg("Tanggal selesai tidak boleh sebelum tanggal mulai.")
            return

        # 3) Hitung durasi haid (mens_days)
        mens_days = (dt - start_dt).days + 1

        # 4) Cek apakah ini lanjutan haid putus-nyambung:
        #    cari haid SEBELUM periode aktif ini
        app.cursor.execute("""
            SELECT id, start_date, end_date, duration_days
            FROM cycles
            WHERE user_id = ? AND start_date < ?
            ORDER BY start_date DESC
            LIMIT 1
        """, (app.current_user_id, start_str))
        prev = app.cursor.fetchone()

        # nilai default untuk cycle_len (panjang siklus)
        cycle_len = None

        if prev:
            prev_id, prev_start_str, prev_end_str, prev_dur = prev
            prev_start_dt = datetime.strptime(prev_start_str, "%Y-%m-%d").date()

            # Jika darah sekarang datang sebelum 15 hari dari awal haid sebelumnya
            # dan haid sebelumnya sudah selesai, anggap PUTUS-NYAMBUNG
            if prev_end_str:
                prev_end_dt = datetime.strptime(prev_end_str, "%Y-%m-%d").date()
            else:
                prev_end_dt = prev_start_dt

            if start_dt > prev_end_dt and (dt - prev_start_dt).days < 15:
                # Gabungkan: pakai start lama (prev_start_dt) dan end baru (dt)
                total_mens_days = (dt - prev_start_dt).days + 1

                # 4a) Hapus periode aktif sementara (karena digabung ke yang lama)
                app.cursor.execute("""
                    DELETE FROM cycles
                    WHERE id = ?
                """, (cycle_id,))

                # 4b) Update periode lama jadi durasi total
                app.cursor.execute("""
                    UPDATE cycles
                    SET end_date = ?, duration_days = ?
                    WHERE id = ?
                """, (end_str, total_mens_days, prev_id))
                app.conn.commit()

                # Ambil cycle_length yang sudah ada di siklus sebelum prev, jika dibutuhkan
                app.cursor.execute("""
                    SELECT cycle_length FROM cycles WHERE id = ?
                """, (prev_id,))
                row2 = app.cursor.fetchone()
                cycle_len = row2[0] if row2 else None

                # cek istihadhah dengan total durasi
                app.check_istihadah(total_mens_days, cycle_len)

                popup.dismiss()
                app.update_avg_cycle_6()
                app.update_cycle_chart()
                self.build_calendar()
                return

            # kalau TIDAK putus-nyambung, hitung panjang siklus (start_now - start_prev)
            cycle_len = (start_dt - prev_start_dt).days
            app.cursor.execute("""
                UPDATE cycles
                SET cycle_length = ?
                WHERE id = ?
            """, (cycle_len, prev_id))
            app.conn.commit()

        # 5) Jika bukan kasus putus-nyambung, cukup selesaikan periode aktif
        app.cursor.execute("""
            UPDATE cycles
            SET end_date = ?, duration_days = ?
            WHERE id = ?
        """, (end_str, mens_days, cycle_id))
        app.conn.commit()

        # 6) Cek istihadhah dengan durasi haid ini dan cycle_len yang barusan dihitung (kalau ada)
        app.check_istihadah(mens_days, cycle_len)

        popup.dismiss()
        app.update_avg_cycle_6()
        app.update_cycle_chart()
        self.build_calendar()



    def _action_delete(self, dt: date, popup: Popup):
        app = self._get_app()
        if not getattr(app, "current_user_id", None):
            popup.dismiss()
            self._show_msg("Silakan login dulu.")
            return

        start_str = dt.strftime("%Y-%m-%d")

        # Dapatkan ID siklus yang akan dihapus
        app.cursor.execute(
            """
            SELECT id FROM cycles
            WHERE user_id = ? AND start_date = ?
            """,
            (app.current_user_id, start_str),
        )
        row = app.cursor.fetchone()
        if not row:
            popup.dismiss()
            self._show_msg("Tidak ada periode dengan tanggal mulai tersebut.")
            return
            
        cycle_id_to_delete = row[0]
        
        # Hapus siklus
        app.cursor.execute(
            """
            DELETE FROM cycles
            WHERE id = ?
            """,
            (cycle_id_to_delete,),
        )
        deleted = app.cursor.rowcount > 0
        app.conn.commit()
        
        # --- PERBAIKI CYCLE_LENGTH SIKLUS SEBELUM/SESUDAH ---
        # Setelah menghapus, kita harus menghitung ulang cycle_length pada siklus sebelumnya (jika ada)
        app.update_cycle_lengths() # Fungsi ini akan ditambahkan ke main.py

        popup.dismiss()
        app.update_avg_cycle_6()
        app.update_cycle_chart()
        self.build_calendar()


    def _show_msg(self, text):
        p = Popup(title="Pemberitahuan", content=Label(text=text, markup=True), size_hint=(0.6, 0.3))
        p.open()

    def prev_month(self, _):
        if self.month == 1:
            self.month = 12
            self.year -= 1
        else:
            self.month -= 1
        self.build_calendar()

    def next_month(self, _):
        if self.month == 12:
            self.month = 1
            self.year += 1
        else:
            self.month += 1
        self.build_calendar()