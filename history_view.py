# history_view.py
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle
from datetime import datetime



WHITE = (1, 1, 1, 1)
BLACK = (0, 0, 0, 1)
PINK = (1, 0.75, 0.87, 1)
PINK2 = (1, 0.63, 0.82, 1)
PINK3 = (1, 0.937, 0.973, 1)


class SmallBoxes(BoxLayout):
    def __init__(self, mens_days, total_days, **kwargs):
        total_days = int(total_days or 0)
        mens_days = int(mens_days or 0)
        super().__init__(orientation="horizontal",
                         spacing=4,
                         size_hint_y=None,
                         height=22,
                         **kwargs)
        total_days = int(total_days or 0)
        mens_days = int(mens_days or 0)
        for i in range(total_days):
            w = BoxLayout(size_hint=(None, 1), width=14)
            with w.canvas.before:
                if i < mens_days:
                    Color(*PINK)
                else:
                    Color(*PINK2)
                w.rect = RoundedRectangle(pos=w.pos, size=w.size, radius=[5])
            w.bind(pos=lambda inst, *_: setattr(inst.rect, "pos", inst.pos))
            w.bind(size=lambda inst, *_: setattr(inst.rect, "size", inst.size))
            self.add_widget(w)


# history_view.py (MODIFIKASI HistoryCard)

# ... (Pastikan semua imports dan warna di atas sudah benar) ...

class HistoryCard(BoxLayout):
    def __init__(self, rec, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=8,
                         size_hint_y=None, height=140, **kwargs)
        with self.canvas.before:
            Color(*WHITE)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[14])
        self.bind(pos=lambda *_: setattr(self.bg, "pos", self.pos))
        self.bind(size=lambda *_: setattr(self.bg, "size", self.size))

        start_txt = rec["start"].strftime("%d %B %Y")
        end_txt = rec["end"].strftime("%d %B %Y") if rec["end"] else "sekarang"
        mens = rec["mens_days"]
        cycle_days = rec["cycle_days"]
        
        # Tentukan teks siklus
        if rec["end"] is None:
            # Periode yang sedang aktif
            cycle_text = "Siklus: Belum selesai"
        elif cycle_days is not None:
            # Siklus sudah dihitung (Start N+1 - Start N)
            cycle_text = f"Siklus: {int(cycle_days)} hari"
        else:
            # Ini adalah siklus terakhir yang sudah selesai (end != None), 
            # tetapi belum ada periode berikutnya untuk menghitung cycle_length.
            cycle_text = "Siklus: Menunggu periode berikutnya"
            
        self.add_widget(Label(text=f"[b]{start_txt} – {end_txt}[/b]", markup=True, color=BLACK, size_hint_y=None, height=26))
        self.add_widget(Label(text=f"Menstruasi: {mens} hari    |    {cycle_text}", color=BLACK, size_hint_y=None, height=22))
        
        cycle_val = int(cycle_days) if cycle_days is not None else int(mens)
        boxes = SmallBoxes(mens_days=mens, total_days=cycle_val)        
        self.add_widget(boxes)


class HistoryView(FloatLayout):    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*PINK3)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda *_: setattr(self.bg, "pos", self.pos))
        self.bind(size=lambda *_: setattr(self.bg, "size", self.size))

        scroll = ScrollView(size_hint=(1, 1), pos_hint={"top": 1})
        container = GridLayout(
            cols=1,
            spacing=12,
            padding=18,
            size_hint_y=None,
        )
        container.bind(minimum_height=container.setter("height"))
        scroll.add_widget(container)
        self.container = container
        self.add_widget(scroll)

        self.load_history()
    
    def on_kv_post(self, base_widget):
        # dipanggil setelah kv selesai load, cocok untuk refresh ulang
        self.load_history()


    def load_history(self):
        app = App.get_running_app()
        self.container.clear_widgets()

        # cek user login
        if not getattr(app, "current_user_id", None):
            self.container.add_widget(
                Label(
                    text="Silakan Login untuk melihat riwayat siklus.",
                    color=BLACK,
                    size_hint_y=None,
                    height=40,
                )
            )
            return

        # ambil data dari tabel cycles
        app.cursor.execute(
            """
            SELECT start_date, end_date, duration_days, cycle_length
            FROM cycles
            WHERE user_id = ?
            ORDER BY start_date DESC
            """,
            (app.current_user_id,),
        )
        rows = app.cursor.fetchall()

        if not rows:
            self.container.add_widget(
                Label(
                    text="Belum ada riwayat siklus yang tersimpan.",
                    color=BLACK,
                    size_hint_y=None,
                    height=40,
                )
            )
            return

        for start_str, end_str, mens_days, cycle_len in rows:
            # konversi string ke date
            start_dt = datetime.strptime(start_str, "%Y-%m-%d").date()
            end_dt = datetime.strptime(end_str, "%Y-%m-%d").date() if end_str else None

            record = {
                "start": start_dt,
                "end": end_dt,
                "mens_days": int(mens_days) if mens_days is not None else 0,
                "cycle_days": int(cycle_len) if cycle_len is not None else None,
}           
            self.container.add_widget(HistoryCard(record))

   
