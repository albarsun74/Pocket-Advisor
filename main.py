import sqlite3, calendar, os, csv, io
from datetime import datetime, date
from pathlib import Path
from collections import defaultdict

from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, RoundedRectangle, Ellipse
from kivy.metrics import dp
from kivy.clock import Clock

DB_NAME = "database.db"

def today_str():
    return datetime.now().strftime("%Y-%m-%d")

def pretty_date(dstr):
    try:
        d = datetime.strptime(dstr, "%Y-%m-%d").date()
        if d == date.today():
            return "Today"
        return d.strftime("%b %d")
    except Exception:
        return str(dstr)

class CalendarPopup(Popup):
    def __init__(self, initial_date, on_pick, **kwargs):
        super().__init__(title="Pick a date", size_hint=(0.95, 0.85), **kwargs)
        self.on_pick = on_pick
        try:
            d = datetime.strptime(initial_date, "%Y-%m-%d").date()
        except Exception:
            d = date.today()
        self.year, self.month = d.year, d.month
        self.build_ui()

    def build_ui(self):
        self.content = BoxLayout(orientation="vertical", spacing=8, padding=12)
        nav = BoxLayout(size_hint_y=None, height=dp(48), spacing=8)
        prev_b = Button(text="<", font_size=20, background_color=(0.72, 0.53, 0.12, 1))
        next_b = Button(text=">", font_size=20, background_color=(0.72, 0.53, 0.12, 1))
        self.month_label = Label(text="", font_size=18, bold=True, color=(1, 0.84, 0.35, 1))
        prev_b.bind(on_release=lambda x: self.change_month(-1))
        next_b.bind(on_release=lambda x: self.change_month(1))
        nav.add_widget(prev_b)
        nav.add_widget(self.month_label)
        nav.add_widget(next_b)
        self.content.add_widget(nav)

        hdr = GridLayout(cols=7, size_hint_y=None, height=dp(28))
        for wd in ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]:
            hdr.add_widget(Label(text=wd, bold=True, font_size=14, color=(1, 0.84, 0.35, 1)))
        self.content.add_widget(hdr)

        self.grid = GridLayout(cols=7, spacing=4)
        self.content.add_widget(self.grid)

        today_b = Button(text="Today", size_hint_y=None, height=dp(46), font_size=16,
                         background_color=(0.15, 0.65, 0.45, 1))
        today_b.bind(on_release=lambda x: self.pick(date.today()))
        self.content.add_widget(today_b)
        self.refresh()

    def change_month(self, delta):
        m = self.month + delta
        y = self.year
        if m < 1: m, y = 12, y - 1
        if m > 12: m, y = 1, y + 1
        self.month, self.year = m, y
        self.refresh()

    def refresh(self):
        self.month_label.text = f"{calendar.month_name[self.month]} {self.year}"
        self.grid.clear_widgets()
        first_weekday, num_days = calendar.monthrange(self.year, self.month)
        for _ in range(first_weekday):
            self.grid.add_widget(Label(text=""))
        for day in range(1, num_days + 1):
            b = Button(text=str(day), font_size=15)
            if date.today() == date(self.year, self.month, day):
                b.background_color = (0.2, 0.7, 0.55, 1)
            else:
                b.background_color = (0.15, 0.15, 0.18, 1)
            b.bind(on_release=lambda x, d=day: self.pick(date(self.year, self.month, d)))
            self.grid.add_widget(b)

    def pick(self, d):
        self.dismiss()
        self.on_pick(d.strftime("%Y-%m-%d"))


class PieChart(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.data = []
        self.bind(pos=self.draw, size=self.draw)

    def set_data(self, data):
        self.data = data
        self.draw()

    def draw(self, *a):
        self.canvas.clear()
        total = sum(v for _, v, _ in self.data)
        if total <= 0:
            return
        d = min(self.width, self.height) * 0.85
        x = self.x + (self.width - d) / 2
        y = self.y + (self.height - d) / 2
        start = 90
        with self.canvas:
            for _, val, col in self.data:
                sweep = 360 * val / total
                Color(*col, 1)
                Ellipse(pos=(x, y), size=(d, d), angle_start=start, angle_end=start + sweep)
                start += sweep


KV = """
<Label>:
    color: 1, 0.84, 0.35, 1
<Button>:
    background_normal: ""
    background_down: ""
    background_color: 0.72, 0.53, 0.12, 1
    color: 1, 1, 1, 1
    bold: True
<Spinner>:
    background_normal: ""
    background_color: 0.25, 0.25, 0.28, 1
    color: 1, 0.9, 0.5, 1

ScreenManager:
    DashboardScreen:
    AddLiveScreen:
    QuickNotesScreen:
    AddNoteScreen:
    AnalyticsScreen:

<DashboardScreen>:
    name: "dashboard"
    BoxLayout:
        orientation: "vertical"
        padding: 12
        spacing: 10

        # Header
        BoxLayout:
            size_hint_y: None
            height: 50
            Label:
                text: "Pocket Analytics"
                font_size: 26
                bold: True
                color: 1, 0.84, 0.2, 1
                halign: "left"
                text_size: self.size
            Label:
                text: "Your Money. Your Rules."
                font_size: 12
                color: 0.8, 0.7, 0.4, 1
                halign: "right"
                text_size: self.size

        # Total Spent Card
        BoxLayout:
            size_hint_y: None
            height: 70
            padding: 12
            canvas.before:
                Color:
                    rgba: 0.12, 0.10, 0.05, 1
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [14]
            Label:
                id: monthly_expense
                text: "Total Spent (Live): $0  |  0 entries"
                font_size: 18
                bold: True
                color: 1, 0.84, 0.25, 1

        # Two Cards Row
        BoxLayout:
            size_hint_y: None
            height: 150
            spacing: 10

            # Live Entry Card (Green)
            Button:
                background_normal: ""
                background_color: 0.08, 0.45, 0.32, 1
                on_release: app.go_tab("live")
                BoxLayout:
                    orientation: "vertical"
                    padding: 10
                    spacing: 4
                    Label:
                        text: "+ LIVE ENTRY"
                        font_size: 13
                        bold: True
                        color: 0.7, 1, 0.85, 1
                        size_hint_y: None
                        height: 20
                    Label:
                        text: "Biggest buy:"
                        font_size: 12
                        color: 0.8, 0.95, 0.9, 1
                        size_hint_y: None
                        height: 18
                    Label:
                        id: biggest_buy_label
                        text: "—"
                        font_size: 20
                        bold: True
                        color: 1, 1, 1, 1
                        size_hint_y: None
                        height: 28
                    Label:
                        text: "Tap to add entry"
                        font_size: 11
                        color: 0.7, 0.9, 0.8, 1

            # Analytics Card (Purple)
            Button:
                background_normal: ""
                background_color: 0.32, 0.15, 0.55, 1
                on_release: app.go_tab("analytics")
                BoxLayout:
                    orientation: "vertical"
                    padding: 10
                    spacing: 2
                    Label:
                        text: "ANALYTICS"
                        font_size: 13
                        bold: True
                        color: 0.9, 0.8, 1, 1
                        size_hint_y: None
                        height: 20
                    Label:
                        id: mean_day_label
                        text: "Mean/day  $0.00"
                        font_size: 13
                        color: 1, 1, 1, 1
                        size_hint_y: None
                        height: 22
                    Label:
                        id: safe_day_label
                        text: "Safe/day   $0.00"
                        font_size: 13
                        color: 1, 1, 1, 1
                        size_hint_y: None
                        height: 22
                    Label:
                        id: balance_label
                        text: "Balance    $0.00"
                        font_size: 13
                        color: 1, 1, 1, 1
                        size_hint_y: None
                        height: 22

        # Quick Notes Row
        Button:
            text: "  Quick Notes"
            font_size: 16
            size_hint_y: None
            height: 52
            background_color: 0.95, 0.95, 0.97, 1
            color: 0.1, 0.1, 0.15, 1
            on_release: app.go_tab("quicknotes")

        # Refund Row
        Button:
            text: "  Refund / Settlement Check"
            font_size: 16
            size_hint_y: None
            height: 52
            background_color: 0.95, 0.95, 0.97, 1
            color: 0.1, 0.1, 0.15, 1
            on_release: app.show_refund_list()

        Label:
            text: "RECENT ENTRIES"
            font_size: 13
            bold: True
            color: 1, 0.84, 0.3, 1
            size_hint_y: None
            height: 24
            halign: "left"
            text_size: self.size

        ScrollView:
            BoxLayout:
                id: transaction_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 6

<AddLiveScreen>:
    name: "addlive"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 16
            spacing: 12

            Label:
                text: "Live Recording"
                font_size: 24
                bold: True
                size_hint_y: None
                height: 34

            TextInput:
                id: item_name
                hint_text: "What did you buy?"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            TextInput:
                id: amount
                hint_text: "Price per piece ($)"
                input_filter: "float"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                on_text: app.update_total_label()
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            TextInput:
                id: location_input
                hint_text: "Location / Store (optional)"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            TextInput:
                id: quantity_input
                hint_text: "Quantity"
                input_filter: "int"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                on_text: app.update_total_label()
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            Label:
                id: total_label
                text: "Total: $0.00"
                font_size: 18
                bold: True
                color: 0.3, 0.95, 0.7, 1
                size_hint_y: None
                height: 30

            Spinner:
                id: category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 16
                size_hint_y: None
                height: 48

            Button:
                id: date_btn
                text: "Date: Today"
                font_size: 15
                size_hint_y: None
                height: 48
                background_color: 0.2, 0.2, 0.25, 1
                on_release: app.open_calendar("live")

            BoxLayout:
                size_hint_y: None
                height: 40
                spacing: 8
                CheckBox:
                    id: refund_check
                    size_hint_x: None
                    width: 36
                Label:
                    text: "Keep for refund / settlement"
                    font_size: 14
                    color: 0.9, 0.85, 0.6, 1

            TextInput:
                id: note
                hint_text: "Note (optional)"
                multiline: True
                font_size: 15
                size_hint_y: None
                height: 70
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            Button:
                text: "Save Live Entry"
                font_size: 17
                size_hint_y: None
                height: 52
                background_color: 0.12, 0.55, 0.40, 1
                on_release: app.save_live()

            Button:
                text: "Back"
                font_size: 16
                size_hint_y: None
                height: 48
                background_color: 0.25, 0.25, 0.30, 1
                on_release: app.go_back()

<QuickNotesScreen>:
    name: "quicknotes"
    BoxLayout:
        orientation: "vertical"
        padding: 12
        spacing: 8

        Label:
            text: "Quick Notes"
            font_size: 24
            bold: True
            size_hint_y: None
            height: 36

        Label:
            text: "Reminders only · Not counted in spending"
            font_size: 13
            color: 0.8, 0.75, 0.5, 1
            size_hint_y: None
            height: 22

        Label:
            id: notes_count
            text: "0 notes"
            font_size: 14
            size_hint_y: None
            height: 24

        ScrollView:
            BoxLayout:
                id: notes_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 8

        BoxLayout:
            size_hint_y: None
            height: 50
            spacing: 8
            Button:
                text: "+ New Quick Note"
                font_size: 15
                background_color: 0.25, 0.40, 0.70, 1
                on_release: app.open_add_note()
            Button:
                text: "Back"
                font_size: 15
                background_color: 0.25, 0.25, 0.30, 1
                on_release: app.go_back()

<AddNoteScreen>:
    name: "addnote"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 16
            spacing: 12

            Label:
                text: "Quick Note"
                font_size: 22
                bold: True
                size_hint_y: None
                height: 34

            TextInput:
                id: note_item
                hint_text: "What to buy?"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            TextInput:
                id: note_amount
                hint_text: "Expected price (optional)"
                input_filter: "float"
                multiline: False
                font_size: 16
                size_hint_y: None
                height: 48
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            Spinner:
                id: note_category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 16
                size_hint_y: None
                height: 48

            Button:
                id: note_date_btn
                text: "Date: Today"
                font_size: 15
                size_hint_y: None
                height: 48
                background_color: 0.2, 0.2, 0.25, 1
                on_release: app.open_calendar("note")

            TextInput:
                id: note_text
                hint_text: "Reminder note"
                multiline: True
                font_size: 15
                size_hint_y: None
                height: 80
                foreground_color: 1, 1, 1, 1
                background_color: 0.15, 0.15, 0.18, 1

            Button:
                text: "Save Quick Note"
                font_size: 17
                size_hint_y: None
                height: 52
                background_color: 0.25, 0.40, 0.70, 1
                on_release: app.save_note()

            Button:
                text: "Back"
                font_size: 16
                size_hint_y: None
                height: 48
                background_color: 0.25, 0.25, 0.30, 1
                on_release: app.go_back()

<AnalyticsScreen>:
    name: "analytics"
    BoxLayout:
        orientation: "vertical"
        padding: 12
        spacing: 10

        Label:
            text: "Analytics"
            font_size: 24
            bold: True
            size_hint_y: None
            height: 36

        ScrollView:
            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 12

                Label:
                    id: score_label
                    text: "Health Score: --"
                    font_size: 18
                    bold: True
                    size_hint_y: None
                    height: 30

                Label:
                    text: "Monthly Budget ($)"
                    font_size: 14
                    size_hint_y: None
                    height: 22

                BoxLayout:
                    size_hint_y: None
                    height: 48
                    spacing: 8
                    TextInput:
                        id: budget_input
                        hint_text: "e.g. 500"
                        input_filter: "float"
                        multiline: False
                        font_size: 16
                        foreground_color: 1, 1, 1, 1
                        background_color: 0.15, 0.15, 0.18, 1
                    Button:
                        text: "Save"
                        size_hint_x: None
                        width: 90
                        font_size: 15
                        background_color: 0.15, 0.55, 0.45, 1
                        on_release: app.save_budget()

                Label:
                    id: budget_label
                    text: ""
                    font_size: 14
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None

                Label:
                    id: mean_label
                    text: ""
                    font_size: 14
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None

                Label:
                    id: limiter_label
                    text: ""
                    font_size: 15
                    bold: True
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None

                Label:
                    text: "Spending by Category"
                    font_size: 15
                    bold: True
                    size_hint_y: None
                    height: 26

                BoxLayout:
                    id: pie_box
                    size_hint_y: None
                    height: 260

                Label:
                    id: pie_legend
                    text: ""
                    font_size: 13
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None

                Label:
                    id: insights_label
                    text: ""
                    font_size: 13
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None

        Button:
            text: "Back to Home"
            font_size: 16
            size_hint_y: None
            height: 50
            background_color: 0.25, 0.25, 0.30, 1
            on_release: app.go_back()
"""

class DashboardScreen(Screen): pass
class AddLiveScreen(Screen): pass
class QuickNotesScreen(Screen): pass
class AddNoteScreen(Screen): pass
class AnalyticsScreen(Screen): pass


class TransactionTracker(App):
    collapsed_dates = set()
    live_date = today_str()
    note_date = today_str()
    editing_live_id = None
    editing_note_id = None

    def build(self):
        try:
            from kivy.core.window import Window
            Window.clearcolor = (0.03, 0.03, 0.04, 1)
            Window.softinput_mode = "below_target"
        except Exception:
            pass
        self.init_db()
        root = Builder.load_string(KV)
        self.add_tab_bars(root)
        return root

    def on_start(self):
        self.load_live()
        self.load_notes()

    def add_tab_bars(self, root):
        tabs = [("Home", "dashboard"), ("+ Live", "live"), ("Notes", "quicknotes"),
                ("Analytics", "analytics"), ("More", "more")]
        active_for = {"dashboard": "dashboard", "addlive": "live",
                      "quicknotes": "quicknotes", "addnote": "quicknotes", "analytics": "analytics"}
        for scr in list(root.screens):
            if not scr.children:
                continue
            inner = scr.children[0]
            scr.remove_widget(inner)
            outer = BoxLayout(orientation="vertical")
            outer.add_widget(inner)
            bar = BoxLayout(size_hint_y=None, height=62, spacing=2, padding=4)
            with bar.canvas.before:
                Color(0.08, 0.08, 0.10, 1)
                Rectangle(pos=bar.pos, size=bar.size)
            bar.bind(pos=lambda w, v: setattr(w.canvas.before.children[-1], "pos", v),
                     size=lambda w, v: setattr(w.canvas.before.children[-1], "size", v))
            for label, name in tabs:
                is_active = active_for.get(scr.name) == name
                btn = Button(text=label, font_size=12, bold=True,
                             background_normal="", background_down="",
                             background_color=(0.15, 0.12, 0.05, 1) if is_active else (0.08, 0.08, 0.10, 1),
                             color=(1, 0.84, 0.25, 1) if is_active else (0.7, 0.7, 0.75, 1))
                btn.bind(on_release=lambda x, n=name: self.go_tab(n))
                bar.add_widget(btn)
            outer.add_widget(bar)
            scr.add_widget(outer)

    def go_tab(self, name):
        if name == "dashboard":
            self.load_live()
            self.root.current = "dashboard"
        elif name == "live":
            self.open_add_live()
        elif name == "quicknotes":
            self.load_notes()
            self.root.current = "quicknotes"
        elif name == "analytics":
            self.load_analytics()
            self.root.current = "analytics"
        elif name == "more":
            self.show_more()

    def show_more(self):
        content = BoxLayout(orientation="vertical", padding=12, spacing=10)
        popup = Popup(title="More", content=content, size_hint=(0.88, 0.5))
        for label, fn in [("Import CSV", self.open_file_manager),
                          ("Export CSV", self.export_csv),
                          ("Refund List", self.show_refund_list)]:
            b = Button(text=label, font_size=16, size_hint_y=None, height=48)
            def make(f):
                return lambda x: (popup.dismiss(), f())
            b.bind(on_release=make(fn))
            content.add_widget(b)
        close = Button(text="Close", font_size=15, size_hint_y=None, height=46,
                       background_color=(0.3, 0.3, 0.35, 1))
        close.bind(on_release=popup.dismiss)
        content.add_widget(close)
        popup.open()

    def show_message(self, title, text):
        content = BoxLayout(orientation="vertical", padding=14, spacing=10)
        lbl = Label(text=text, font_size=15, size_hint_y=None, height=120)
        lbl.text_size = (self.root.width * 0.75, None)
        content.add_widget(lbl)
        btn = Button(text="OK", size_hint_y=None, height=46, font_size=16,
                     background_color=(0.15, 0.55, 0.45, 1))
        content.add_widget(btn)
        popup = Popup(title=title, content=content, size_hint=(0.88, 0.42))
        btn.bind(on_release=popup.dismiss)
        popup.open()

    def init_db(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.cursor = self.conn.cursor()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL DEFAULT 0,
                category TEXT, note TEXT, date TEXT, item_name TEXT,
                refund_check INTEGER DEFAULT 0, location TEXT,
                quantity INTEGER DEFAULT 1, unit_price REAL DEFAULT 0)
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS quick_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT, expected_amount REAL DEFAULT 0,
                category TEXT, date TEXT, note TEXT, done INTEGER DEFAULT 0)
        """)
        self.cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        self.conn.commit()

        cols = [r[1] for r in self.cursor.execute("PRAGMA table_info(transactions)")]
        for col, typ in [("item_name", "TEXT"), ("refund_check", "INTEGER DEFAULT 0"),
                         ("note", "TEXT"), ("date", "TEXT"), ("location", "TEXT"),
                         ("quantity", "INTEGER DEFAULT 1"), ("unit_price", "REAL DEFAULT 0")]:
            if col not in cols:
                try:
                    self.cursor.execute(f"ALTER TABLE transactions ADD COLUMN {col} {typ}")
                except Exception:
                    pass
        self.conn.commit()

    def open_calendar(self, which):
        current = self.live_date if which == "live" else self.note_date
        def on_pick(dstr):
            if which == "live":
                self.live_date = dstr
                self.root.get_screen("addlive").ids.date_btn.text = "Date: " + dstr
            else:
                self.note_date = dstr
                self.root.get_screen("addnote").ids.note_date_btn.text = "Date: " + dstr
        CalendarPopup(current, on_pick).open()

    def update_total_label(self):
        try:
            s = self.root.get_screen("addlive")
            unit = float(s.ids.amount.text or 0)
            qty = int(float(s.ids.quantity_input.text or 1)) or 1
            total = unit * qty
            s.ids.total_label.text = f"Total: ${total:,.2f}" + (f"  ({qty} × ${unit:,.2f})" if qty > 1 else "")
        except Exception:
            pass

    def go_back(self):
        self.editing_live_id = None
        self.editing_note_id = None
        self.load_live()
        self.load_notes()
        self.root.current = "dashboard"

    def open_add_live(self):
        self.editing_live_id = None
        s = self.root.get_screen("addlive")
        for fid in ("item_name", "amount", "location_input", "note"):
            s.ids[fid].text = ""
        s.ids.quantity_input.text = "1"
        s.ids.category.text = "Food"
        s.ids.refund_check.active = False
        self.live_date = today_str()
        s.ids.date_btn.text = "Date: " + self.live_date
        s.ids.total_label.text = "Total: $0.00"
        self.root.current = "addlive"

    def save_live(self):
        s = self.root.get_screen("addlive")
        item = s.ids.item_name.text.strip()
        if not item:
            self.show_message("Need item", "Enter what you bought.")
            return
        try:
            unit = float(s.ids.amount.text or 0)
            qty = int(float(s.ids.quantity_input.text or 1)) or 1
        except Exception:
            unit, qty = 0.0, 1
        total = unit * qty
        category = s.ids.category.text or "Other"
        note = s.ids.note.text.strip()
        location = s.ids.location_input.text.strip()
        refund = 1 if s.ids.refund_check.active else 0

        if self.editing_live_id:
            self.cursor.execute(
                "UPDATE transactions SET amount=?,category=?,note=?,date=?,item_name=?,refund_check=?,location=?,quantity=?,unit_price=? WHERE id=?",
                (total, category, note, self.live_date, item, refund, location, qty, unit, self.editing_live_id))
        else:
            self.cursor.execute(
                "INSERT INTO transactions (amount,category,note,date,item_name,refund_check,location,quantity,unit_price) VALUES (?,?,?,?,?,?,?,?,?)",
                (total, category, note, self.live_date, item, refund, location, qty, unit))
        self.conn.commit()
        self.editing_live_id = None
        self.show_message("Saved", f"{item} saved.")
        self.load_live()
        self.root.current = "dashboard"

    def edit_live(self, row_id):
        self.cursor.execute("SELECT amount,category,note,date,item_name,refund_check,location,quantity,unit_price FROM transactions WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        self.editing_live_id = row_id
        self.live_date = r[3] or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = r[4] or ""
        s.ids.amount.text = str(r[8] or r[0] or "")
        s.ids.category.text = r[1] or "Other"
        s.ids.date_btn.text = "Date: " + self.live_date
        s.ids.refund_check.active = bool(r[5])
        s.ids.note.text = r[2] or ""
        s.ids.location_input.text = r[6] or ""
        s.ids.quantity_input.text = str(r[7] or 1)
        self.update_total_label()
        self.root.current = "addlive"

    def delete_live(self, row_id):
        self.cursor.execute("DELETE FROM transactions WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_live()

    def show_refund_list(self):
        self.cursor.execute("SELECT item_name,amount,category,date FROM transactions WHERE refund_check=1 ORDER BY date DESC")
        rows = self.cursor.fetchall()
        if not rows:
            self.show_message("Refund List", "No entries marked for refund.")
            return
        txt = "\n".join([f"• {r[0]} — ${r[1]:.2f} | {r[2]} | {r[3]}" for r in rows])
        self.show_message("Refund / Settlement", txt[:900])

    def load_live(self):
        box = self.root.get_screen("dashboard").ids.transaction_list
        box.clear_widgets()
        self.cursor.execute(
            "SELECT id,amount,category,note,date,item_name,refund_check,location,quantity,unit_price FROM transactions ORDER BY date DESC, id DESC")
        rows = self.cursor.fetchall()
        total = sum(r[1] for r in rows)
        self.root.get_screen("dashboard").ids.monthly_expense.text = f"Total Spent (Live): ${total:,.2f}  |  {len(rows)} entries"

        # Biggest buy
        if rows:
            biggest = max(rows, key=lambda x: x[1])
            self.root.get_screen("dashboard").ids.biggest_buy_label.text = f"{biggest[5] or 'Item'}\n${biggest[1]:,.2f}"
        else:
            self.root.get_screen("dashboard").ids.biggest_buy_label.text = "—"

        # Quick stats for the purple card
        now = date.today()
        ym = now.strftime("%Y-%m")
        day = now.day or 1
        month_rows = [r for r in rows if str(r[4]).startswith(ym)]
        month_total = sum(r[1] for r in month_rows)
        mean_day = month_total / day if day else 0
        budget = self.get_budget()
        days_in_month = calendar.monthrange(now.year, now.month)[1]
        safe_day = budget / days_in_month if budget else 0
        balance = budget - month_total if budget else 0

        dash = self.root.get_screen("dashboard")
        dash.ids.mean_day_label.text = f"Mean/day  ${mean_day:,.2f}"
        dash.ids.safe_day_label.text = f"Safe/day   ${safe_day:,.2f}"
        dash.ids.balance_label.text = f"Balance    ${balance:,.2f}"

        if not rows:
            box.add_widget(Label(text="No entries yet. Tap + Live Entry.", font_size=14,
                                 size_hint_y=None, height=50, color=(0.7, 0.65, 0.4, 1)))
            return

        for row_id, amount, category, note, dstr, item, refund, loc, qty, unit in rows[:30]:
            row = BoxLayout(size_hint_y=None, height=56, padding=(8, 4), spacing=6)
            with row.canvas.before:
                Color(0.10, 0.10, 0.12, 1)
                RoundedRectangle(pos=row.pos, size=row.size, radius=[10])
            def upd(inst, *a):
                inst.canvas.before.clear()
                with inst.canvas.before:
                    Color(0.10, 0.10, 0.12, 1)
                    RoundedRectangle(pos=inst.pos, size=inst.size, radius=[10])
            row.bind(pos=upd, size=upd)

            left = BoxLayout(orientation="vertical")
            left.add_widget(Label(text=str(item or "Item"), font_size=15, bold=True,
                                  color=(1, 0.9, 0.5, 1), halign="left", size_hint_y=None, height=24))
            left.add_widget(Label(text=f"{pretty_date(dstr)}  ·  {category or 'Other'}", font_size=12,
                                  color=(0.7, 0.7, 0.75, 1), halign="left", size_hint_y=None, height=20))
            row.add_widget(left)

            right = BoxLayout(orientation="vertical", size_hint_x=None, width=100)
            right.add_widget(Label(text=f"${amount:,.2f}", font_size=15, bold=True,
                                   color=(1, 0.84, 0.25, 1), halign="right"))
            btns = BoxLayout(size_hint_y=None, height=24, spacing=4)
            e = Button(text="Edit", font_size=11, background_color=(0.2, 0.3, 0.5, 1))
            d = Button(text="Del", font_size=11, background_color=(0.5, 0.2, 0.25, 1))
            e.bind(on_release=lambda x, rid=row_id: self.edit_live(rid))
            d.bind(on_release=lambda x, rid=row_id: self.delete_live(rid))
            btns.add_widget(e)
            btns.add_widget(d)
            right.add_widget(btns)
            row.add_widget(right)
            box.add_widget(row)

    # ---------- Notes ----------
    def open_add_note(self):
        self.editing_note_id = None
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = ""
        s.ids.note_amount.text = ""
        s.ids.note_category.text = "Food"
        s.ids.note_text.text = ""
        self.note_date = today_str()
        s.ids.note_date_btn.text = "Date: " + self.note_date
        self.root.current = "addnote"

    def save_note(self):
        s = self.root.get_screen("addnote")
        item = s.ids.note_item.text.strip() or s.ids.note_text.text.strip()[:30]
        if not item:
            self.show_message("Need something", "Enter what to buy.")
            return
        try:
            amt = float(s.ids.note_amount.text or 0)
        except Exception:
            amt = 0.0
        if self.editing_note_id:
            self.cursor.execute("UPDATE quick_notes SET item_name=?,expected_amount=?,category=?,date=?,note=? WHERE id=?",
                                (item, amt, s.ids.note_category.text, self.note_date, s.ids.note_text.text, self.editing_note_id))
        else:
            self.cursor.execute("INSERT INTO quick_notes (item_name,expected_amount,category,date,note) VALUES (?,?,?,?,?)",
                                (item, amt, s.ids.note_category.text, self.note_date, s.ids.note_text.text))
        self.conn.commit()
        self.editing_note_id = None
        self.show_message("Saved", "Quick Note saved.")
        self.load_notes()
        self.root.current = "quicknotes"

    def edit_note(self, row_id):
        self.cursor.execute("SELECT item_name,expected_amount,category,date,note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        self.editing_note_id = row_id
        self.note_date = r[3] or today_str()
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = r[0] or ""
        s.ids.note_amount.text = str(r[1] or "")
        s.ids.note_category.text = r[2] or "Food"
        s.ids.note_date_btn.text = "Date: " + self.note_date
        s.ids.note_text.text = r[4] or ""
        self.root.current = "addnote"

    def delete_note(self, row_id):
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_notes()

    def complete_note_to_live(self, row_id):
        self.cursor.execute("SELECT item_name,expected_amount,category,date,note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.editing_live_id = None
        self.live_date = r[3] or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = r[0] or ""
        s.ids.amount.text = str(r[1] or "")
        s.ids.category.text = r[2] or "Food"
        s.ids.date_btn.text = "Date: " + self.live_date
        s.ids.note.text = r[4] or ""
        s.ids.refund_check.active = False
        self.load_notes()
        self.root.current = "addlive"

    def load_notes(self):
        box = self.root.get_screen("quicknotes").ids.notes_list
        box.clear_widgets()
        self.cursor.execute("SELECT id,item_name,expected_amount,category,date,note FROM quick_notes ORDER BY date ASC, id DESC")
        rows = self.cursor.fetchall()
        self.root.get_screen("quicknotes").ids.notes_count.text = f"{len(rows)} notes"
        if not rows:
            box.add_widget(Label(text="No quick notes yet.", font_size=14, size_hint_y=None, height=40,
                                 color=(0.7, 0.65, 0.4, 1)))
            return
        for row_id, item, amt, cat, dstr, note in rows:
            row = BoxLayout(orientation="vertical", size_hint_y=None, height=78, padding=8, spacing=2)
            with row.canvas.before:
                Color(0.10, 0.10, 0.12, 1)
                RoundedRectangle(pos=row.pos, size=row.size, radius=[10])
            def upd(inst, *a):
                inst.canvas.before.clear()
                with inst.canvas.before:
                    Color(0.10, 0.10, 0.12, 1)
                    RoundedRectangle(pos=inst.pos, size=inst.size, radius=[10])
            row.bind(pos=upd, size=upd)
            row.add_widget(Label(text=f"{item or 'Note'}  ·  {cat or 'Other'}  {'~$'+str(int(amt)) if amt else ''}",
                                 font_size=14, color=(1, 0.9, 0.5, 1), size_hint_y=None, height=24))
            if note:
                row.add_widget(Label(text=note, font_size=12, color=(0.7, 0.7, 0.75, 1), size_hint_y=None, height=18))
            btns = BoxLayout(size_hint_y=None, height=28, spacing=6)
            b1 = Button(text="Bought → Live", font_size=12, background_color=(0.12, 0.5, 0.4, 1))
            b2 = Button(text="Edit", font_size=12, background_color=(0.2, 0.3, 0.5, 1))
            b3 = Button(text="Del", font_size=12, background_color=(0.5, 0.2, 0.25, 1))
            b1.bind(on_release=lambda x, rid=row_id: self.complete_note_to_live(rid))
            b2.bind(on_release=lambda x, rid=row_id: self.edit_note(rid))
            b3.bind(on_release=lambda x, rid=row_id: self.delete_note(rid))
            btns.add_widget(b1)
            btns.add_widget(b2)
            btns.add_widget(b3)
            row.add_widget(btns)
            box.add_widget(row)

    # ---------- CSV ----------
    def open_file_manager(self):
        try:
            from android import activity as android_activity
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType("*/*")
            def on_result(request_code, result_code, data):
                try: android_activity.unbind(on_activity_result=on_result)
                except Exception: pass
                if result_code != -1 or data is None: return
                try:
                    uri = data.getData()
                    stream = PythonActivity.mActivity.getContentResolver().openInputStream(uri)
                    reader = autoclass("java.io.BufferedReader")(autoclass("java.io.InputStreamReader")(stream, "UTF-8"))
                    parts = []
                    while True:
                        line = reader.readLine()
                        if line is None: break
                        parts.append(str(line))
                    reader.close()
                    Clock.schedule_once(lambda dt: self.import_csv(text="\n".join(parts)), 0)
                except Exception as e:
                    Clock.schedule_once(lambda dt: self.show_message("Import error", str(e)[:200]), 0)
            android_activity.bind(on_activity_result=on_result)
            PythonActivity.mActivity.startActivityForResult(intent, 9911)
            return
        except Exception:
            pass
        # Desktop fallback
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        chooser = FileChooserListView(filters=["*.csv", "*.CSV"])
        content.add_widget(chooser)
        btn_row = BoxLayout(size_hint_y=None, height=48, spacing=8)
        ok = Button(text="Import", font_size=15)
        cancel = Button(text="Cancel", font_size=15)
        btn_row.add_widget(ok)
        btn_row.add_widget(cancel)
        content.add_widget(btn_row)
        popup = Popup(title="Import CSV", content=content, size_hint=(0.95, 0.9))
        ok.bind(on_release=lambda x: (popup.dismiss(), self.import_csv(path=chooser.selection[0]) if chooser.selection else None))
        cancel.bind(on_release=popup.dismiss)
        popup.open()

    def import_csv(self, path=None, text=None):
        try:
            if text is not None:
                lines = text.splitlines(True)
            else:
                with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
                    lines = f.readlines()
            header_idx = 0
            for i, line in enumerate(lines):
                if "date" in line.lower() and ("item" in line.lower() or "amount" in line.lower()):
                    header_idx = i
                    break
            reader = csv.DictReader(io.StringIO("".join(lines[header_idx:])))
            if not reader.fieldnames:
                self.show_message("Import", "No columns found.")
                return
            cols = {str(c).lower().strip(): c for c in reader.fieldnames if c}
            def get(row, *names):
                for n in names:
                    if n in cols and row.get(cols[n]):
                        return str(row.get(cols[n])).strip()
                for n in names:
                    for k in cols:
                        if n in k and row.get(cols[k]):
                            return str(row.get(cols[k])).strip()
                return ""
            def money(s):
                try: return float(str(s).replace(",", "").replace("$", "").replace("₹", "").strip() or 0)
                except: return 0.0
            imported = 0
            for row in reader:
                item = get(row, "item_name", "item", "description", "name")
                if not item or item.lower() in ("total", "total spent"): continue
                amount = money(get(row, "total amount", "amount", "total"))
                unit = money(get(row, "unit_price", "unit price", "price"))
                try: qty = int(float(get(row, "quantity", "qty") or 1)) or 1
                except: qty = 1
                if amount == 0 and unit > 0: amount = unit * qty
                if amount == 0: continue
                if unit == 0: unit = amount / qty
                cat = get(row, "category") or "Other"
                note = get(row, "note", "notes")
                loc = get(row, "location", "store")
                dstr = today_str()
                raw = get(row, "date")
                if raw:
                    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
                        try:
                            dstr = datetime.strptime(raw[:10], fmt).strftime("%Y-%m-%d")
                            break
                        except: pass
                self.cursor.execute(
                    "INSERT INTO transactions (amount,category,note,date,item_name,refund_check,location,quantity,unit_price) VALUES (?,?,?,?,?,?,?,?,?)",
                    (amount, cat, note, dstr, item, 0, loc, qty, unit))
                imported += 1
            self.conn.commit()
            self.load_live()
            self.show_message("Import Successful", f"{imported} transactions imported.")
        except Exception as e:
            self.show_message("Import Error", str(e)[:220])

    def export_csv(self):
        try:
            self.cursor.execute("SELECT date,item_name,category,quantity,unit_price,amount,location,note,refund_check FROM transactions ORDER BY date DESC")
            rows = self.cursor.fetchall()
            if not rows:
                self.show_message("Export", "No entries to export.")
                return
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["date", "item", "category", "quantity", "unit_price", "total amount", "location", "notes", "refund_check"])
            w.writerows(rows)
            text = buf.getvalue()
            try:
                from android import activity as android_activity
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_CREATE_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("text/csv")
                intent.putExtra(Intent.EXTRA_TITLE, "pocket_analytics_export.csv")
                def on_result(request_code, result_code, data):
                    try: android_activity.unbind(on_activity_result=on_result)
                    except: pass
                    if result_code != -1 or data is None: return
                    try:
                        stream = PythonActivity.mActivity.getContentResolver().openOutputStream(data.getData())
                        stream.write(autoclass("java.lang.String")(text).getBytes("UTF-8"))
                        stream.close()
                        Clock.schedule_once(lambda dt: self.show_message("Exported", f"{len(rows)} entries saved."), 0)
                    except Exception as e:
                        Clock.schedule_once(lambda dt: self.show_message("Export failed", str(e)[:180]), 0)
                android_activity.bind(on_activity_result=on_result)
                PythonActivity.mActivity.startActivityForResult(intent, 9912)
                return
            except Exception:
                pass
            with open("pocket_analytics_export.csv", "w", encoding="utf-8") as f:
                f.write(text)
            self.show_message("Exported", f"{len(rows)} entries saved.")
        except Exception as e:
            self.show_message("Export failed", str(e)[:200])

    def get_budget(self):
        try:
            self.cursor.execute("SELECT value FROM settings WHERE key='monthly_budget'")
            r = self.cursor.fetchone()
            return float(r[0]) if r else 0.0
        except: return 0.0

    def save_budget(self):
        try:
            val = float(self.root.get_screen("analytics").ids.budget_input.text or 0)
        except: val = 0
        self.cursor.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('monthly_budget',?)", (str(val),))
        self.conn.commit()
        self.load_analytics()

    def load_analytics(self):
        a = self.root.get_screen("analytics")
        budget = self.get_budget()
        if budget and not a.ids.budget_input.text:
            a.ids.budget_input.text = str(int(budget)) if budget == int(budget) else str(budget)
        now = date.today()
        ym = now.strftime("%Y-%m")
        days_in_month = calendar.monthrange(now.year, now.month)[1]
        day = now.day or 1
        self.cursor.execute("SELECT amount,category,date,refund_check FROM transactions WHERE substr(date,1,7)=?", (ym,))
        rows = self.cursor.fetchall()
        total = sum(float(r[0] or 0) for r in rows)
        count = len(rows)
        mean_entry = total / count if count else 0
        mean_day = total / day
        projected = mean_day * days_in_month

        if budget > 0:
            left = budget - total
            pct = total / budget * 100
            expected = budget * day / days_in_month
            a.ids.budget_label.text = f"This month: ${total:,.2f} of ${budget:,.2f} ({pct:.0f}%)\nLeft: ${left:,.2f}  |  Expected by today: ${expected:,.2f}"
            if total > budget:
                status, score = f"Over budget by ${total-budget:,.2f}", 55
            elif projected > budget:
                status, score = f"Over pace — projected ${projected:,.2f}", 72
            else:
                status, score = "On track with budget", 100
            a.ids.limiter_label.text = status
        else:
            a.ids.budget_label.text = f"This month: ${total:,.2f}\nSet a monthly budget above."
            a.ids.limiter_label.text = "No budget set yet"
            score = 100

        a.ids.mean_label.text = f"Avg per entry: ${mean_entry:,.2f} ({count} entries)\nAvg per day: ${mean_day:,.2f}  |  Projected: ${projected:,.2f}"
        a.ids.score_label.text = f"Health Score: {score}/100"

        by = defaultdict(float)
        for amt, cat, _, _ in rows:
            by[str(cat or "Other")] += float(amt or 0)
        colors = [(0.2,0.55,0.95),(0.95,0.45,0.2),(0.25,0.8,0.45),(0.9,0.75,0.2),(0.7,0.35,0.9),(0.2,0.8,0.85)]
        data = [(k, v, colors[i % len(colors)]) for i, (k, v) in enumerate(sorted(by.items(), key=lambda x: -x[1])) if v > 0]
        a.ids.pie_box.clear_widgets()
        pie = PieChart(size_hint=(1, 1))
        pie.set_data(data)
        a.ids.pie_box.add_widget(pie)
        a.ids.pie_legend.text = "\n".join([f"■ {k}: ${v:,.2f} ({v/total*100:.0f}%)" if total else f"■ {k}: ${v:,.2f}" for k,v,_ in data]) or "No spending this month."
        a.ids.insights_label.text = f"Biggest category: {max(by, key=by.get) if by else '—'}"


if __name__ == "__main__":
    TransactionTracker().run()
