import sqlite3
import pandas as pd
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.graphics import Color, Rectangle
from arabic_reshaper import reshape
from bidi.algorithm import get_display

# دالة معالجة اللغة العربية لمنع ظهور المربعات
def ar(text):
    if not text: return ""
    return get_display(reshape(str(text)))

# --- إعداد قاعدة البيانات ---
conn = sqlite3.connect('alsadeeq_office.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT UNIQUE)''')
c.execute('''CREATE TABLE IF NOT EXISTS records 
             (id INTEGER PRIMARY KEY, cust_id INTEGER, detail TEXT, amount REAL, type TEXT)''')
conn.commit()

# --- شاشة الدخول ---
class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.8, 0, 0, 1) # الخلفية الحمراء المطلوبة
            self.rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._update_rect, pos=self._update_rect)

        layout = BoxLayout(orientation='vertical', padding=40, spacing=20)
        layout.add_widget(Label(text=ar("مكتب الصديق للمناسبات"), font_name="myfont.ttf", font_size='32sp', bold=True))
        layout.add_widget(Label(text=ar("سجل الديون الإفتراضي"), font_name="myfont.ttf", font_size='20sp'))
        
        btn_enter = Button(text=ar("دخول التطبيق"), font_name="myfont.ttf", size_hint=(0.6, 0.15), pos_hint={'center_x': 0.5})
        btn_enter.bind(on_press=lambda x: setattr(self.manager, 'current', 'main'))
        layout.add_widget(btn_enter)
        
        layout.add_widget(Label(text=ar("تنفيذ وبرمجة عبود الطائي"), font_name="myfont.ttf", font_size='14sp'))
        self.add_widget(layout)

    def _update_rect(self, instance, value):
        self.rect.pos = self.pos
        self.rect.size = self.size

# --- الشاشة الرئيسية (البحث والقائمة) ---
class MainScreen(Screen):
    def on_enter(self): self.refresh_list()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # صندوق البحث والإضافة
        top_bar = BoxLayout(size_hint_y=None, height=50, spacing=5)
        self.search_in = TextInput(hint_text=ar("ابحث أو أضف زبون..."), font_name="myfont.ttf", multiline=False)
        add_btn = Button(text=ar("إضافة زبون"), font_name="myfont.ttf", size_hint_x=0.3)
        add_btn.bind(on_press=self.add_customer)
        
        top_bar.add_widget(self.search_in)
        top_bar.add_widget(add_btn)
        self.layout.add_widget(top_bar)
        
        # قائمة الزبائن
        self.scroll = ScrollView()
        self.grid = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter('height'))
        self.scroll.add_widget(self.grid)
        self.layout.add_widget(self.scroll)
        
        self.add_widget(self.layout)

    def add_customer(self, instance):
        name = self.search_in.text.strip()
        if name:
            try:
                c.execute("INSERT INTO customers (name) VALUES (?)", (name,))
                conn.commit()
                self.refresh_list()
                self.search_in.text = ""
            except: pass

    def refresh_list(self):
        self.grid.clear_widgets()
        c.execute("SELECT * FROM customers")
        for cust in c.fetchall():
            btn = Button(text=ar(cust[1]), font_name="myfont.ttf", size_hint_y=None, height=60)
            btn.bind(on_press=lambda inst, c_data=cust: self.open_details(c_data))
            self.grid.add_widget(btn)

    def open_details(self, cust_data):
        self.manager.get_screen('details').cust_info = cust_data
        self.manager.current = 'details'
        # --- صفحة الزبون (التفاصيل، المبالغ، التسديد) ---
class DetailsScreen(Screen):
    cust_info = None

    def on_enter(self):
        self.title_lbl.text = ar(f"سجل الزبون: {self.cust_info[1]}")
        self.refresh_records()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=10, spacing=8)
        
        self.title_lbl = Label(font_name="myfont.ttf", font_size='22sp', size_hint_y=None, height=50)
        layout.add_widget(self.title_lbl)
        
        # حقول الإدخال
        self.det_in = TextInput(hint_text=ar("التفاصيل (مثلاً: تجهيز عرس)"), font_name="myfont.ttf", size_hint_y=None, height=45)
        self.amt_in = TextInput(hint_text=ar("المبلغ"), font_name="myfont.ttf", input_filter='float', size_hint_y=None, height=45)
        
        # أزرار العمليات
        btn_box = BoxLayout(size_hint_y=None, height=50, spacing=5)
        btn_add = Button(text=ar("إضافة دين (+)"), font_name="myfont.ttf", background_color=(0.8, 0, 0, 1))
        btn_pay = Button(text=ar("تسديد مالي (-)"), font_name="myfont.ttf", background_color=(0, 0.6, 0, 1))
        
        btn_add.bind(on_press=lambda x: self.save_record("دين"))
        btn_pay.bind(on_press=lambda x: self.save_record("تسديد"))
        
        btn_box.add_widget(btn_add)
        btn_box.add_widget(btn_pay)
        layout.add_widget(self.det_in)
        layout.add_widget(self.amt_in)
        layout.add_widget(btn_box)

        # عرض السجل والمجموع
        self.scroll = ScrollView()
        self.rec_lbl = Label(font_name="myfont.ttf", size_hint_y=None, halign="right", valign="top")
        self.rec_lbl.bind(texture_size=self.rec_lbl.setter('size'))
        self.scroll.add_widget(self.rec_lbl)
        layout.add_widget(self.scroll)
        
        back_btn = Button(text=ar("رجوع للقائمة"), font_name="myfont.ttf", size_hint_y=None, height=50)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'main'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)

    def save_record(self, r_type):
        if self.amt_in.text:
            val = float(self.amt_in.text)
            final_val = val if r_type == "دين" else -val
            c.execute("INSERT INTO records (cust_id, detail, amount, type) VALUES (?,?,?,?)",
                      (self.cust_info[0], self.det_in.text, final_val, r_type))
            conn.commit()
            self.amt_in.text = ""; self.det_in.text = ""
            self.refresh_records()

    def refresh_records(self):
        c.execute("SELECT detail, amount, type FROM records WHERE cust_id=?", (self.cust_info[0],))
        rows = c.fetchall()
        total = sum(r[1] for r in rows)
        text_lines = [f"{r[0]} | {abs(r[1])} ({ar(r[2])})" for r in rows]
        self.rec_lbl.text = ar("\n".join(text_lines) + f"\n\nصافي الدين المتبقي: {total}")

class SadeeqApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(MainScreen(name='main'))
        sm.add_widget(DetailsScreen(name='details'))
        return sm

if __name__ == '__main__':
    SadeeqApp().run()
    