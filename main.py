import os
import sqlite3
from datetime import date
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup

LOW_PERCENT = 40

try:
    from plyer import notification
except:
    notification = None

try:
    from android.storage import app_storage_path
    db_path = os.path.join(app_storage_path(), "store.db")
except:
    db_path = "store.db"

conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,price REAL,stock INTEGER,initial_stock INTEGER)")
cur.execute("CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,product_id INTEGER,product_name TEXT,price REAL,qty INTEGER,sale_date TEXT)")
for sql in ["ALTER TABLE sales ADD COLUMN product_id INTEGER",
            "ALTER TABLE products ADD COLUMN initial_stock INTEGER"]:
    try: cur.execute(sql)
    except: pass
conn.commit()

class Main(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=10, spacing=6, **kw)
        self.add_widget(Label(text="SARI SARI STORE", size_hint_y=None, height=30, font_size=22))

        self.alert = Label(text="", size_hint_y=None, height=0, markup=True, halign="center")
        self.alert.bind(size=self.alert.setter("text_size"))
        self.add_widget(self.alert)

        self.total = Label(text="", size_hint_y=None, height=55, font_size=18, halign="center")
        self.total.bind(size=self.total.setter("text_size"))
        self.add_widget(self.total)

        row = BoxLayout(size_hint_y=None, height=55, spacing=5)
        b1 = Button(text="RESET SALES")
        b1.bind(on_press=lambda x: self.confirm("Reset sales today?", self.reset_sales))
        b2 = Button(text="CLEAR ALL")
        b2.bind(on_press=lambda x: self.confirm("Delete ALL?", self.clear_all))
        row.add_widget(b1); row.add_widget(b2)
        self.add_widget(row)

        self.name = TextInput(hint_text="Product name", multiline=False, size_hint_y=None, height=45)
        self.add_widget(self.name)

        row2 = BoxLayout(size_hint_y=None, height=45, spacing=5)
        self.price = TextInput(hint_text="Price", input_filter="float", multiline=False)
        self.stock = TextInput(hint_text="Stock", input_filter="int", multiline=False)
        row2.add_widget(self.price); row2.add_widget(self.stock)
        self.add_widget(row2)

        add = Button(text="ADD PRODUCT", size_hint_y=None, height=50)
        add.bind(on_press=self.add_product)
        self.add_widget(add)

        self.list = GridLayout(cols=1, spacing=10, size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll = ScrollView(); scroll.add_widget(self.list)
        self.add_widget(scroll)
        self.refresh()

    def confirm(self, msg, action):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        box.add_widget(Label(text=msg))
        btns = BoxLayout(size_hint_y=None, height=50, spacing=5)
        yes = Button(text="YES"); no = Button(text="CANCEL")
        btns.add_widget(yes); btns.add_widget(no); box.add_widget(btns)
        pop = Popup(title="Confirm", content=box, size_hint=(0.85, 0.4))
        yes.bind(on_press=lambda x: (action(), pop.dismiss()))
        no.bind(on_press=pop.dismiss)
        pop.open()

    def restock_popup(self, pid, name):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        box.add_widget(Label(text=f"Add stock to {name}\nIlan idadagdag?", halign="center"))
        qty = TextInput(hint_text="Example: 24", input_filter="int", multiline=False, size_hint_y=None, height=50)
        box.add_widget(qty)
        btns = BoxLayout(size_hint_y=None, height=50, spacing=5)
        yes = Button(text="ADD STOCK"); no = Button(text="CANCEL")
        btns.add_widget(yes); btns.add_widget(no); box.add_widget(btns)
        pop = Popup(title="Restock", content=box, size_hint=(0.85, 0.5))
        def do_restock(x):
            if not qty.text: return
            amount = int(qty.text)
            if amount <= 0: return
            cur.execute("SELECT stock FROM products WHERE id=?", (pid,))
            new_stock = cur.fetchone()[0] + amount
            cur.execute("UPDATE products SET stock=?,initial_stock=? WHERE id=?", (new_stock, new_stock, pid))
            conn.commit(); pop.dismiss(); self.refresh()
        yes.bind(on_press=do_restock)
        no.bind(on_press=pop.dismiss)
        pop.open()

    def show_alert(self, name, stock, initial):
        msg = f"{name}: only {stock}/{initial} left"
        if notification:
            try: notification.notify(title="Low Stock Alert", message=msg, timeout=10)
            except: pass
        def open_pop(dt):
            box = BoxLayout(orientation="vertical", padding=10, spacing=10)
            box.add_widget(Label(text=f"LOW STOCK!\n\n{msg}\nTime to restock.", halign="center"))
            ok = Button(text="OK", size_hint_y=None, height=50)
            box.add_widget(ok)
            pop = Popup(title="LOW STOCK ALERT", content=box, size_hint=(0.85, 0.45), auto_dismiss=False)
            ok.bind(on_press=pop.dismiss)
            pop.open()
        Clock.schedule_once(open_pop, 0.2)

    def check_low(self, pid):
        cur.execute("SELECT name,stock,initial_stock FROM products WHERE id=?", (pid,))
        name, stock, initial = cur.fetchone()
        if initial and stock <= initial * LOW_PERCENT / 100:
            self.show_alert(name, stock, initial)

    def reset_sales(self):
        cur.execute("DELETE FROM sales WHERE sale_date=?", (str(date.today()),))
        conn.commit(); self.refresh()

    def clear_all(self):
        cur.execute("DELETE FROM products"); cur.execute("DELETE FROM sales")
        conn.commit(); self.refresh()

    def add_product(self, x):
        if not self.name.text or not self.price.text or not self.stock.text: return
        s = int(self.stock.text)
        cur.execute("INSERT INTO products(name,price,stock,initial_stock) VALUES(?,?,?,?)",
                    (self.name.text.strip(), float(self.price.text), s, s))
        conn.commit()
        self.name.text = self.price.text = self.stock.text = ""
        self.refresh()

    def sell(self, pid):
        cur.execute("SELECT name,price,stock FROM products WHERE id=?", (pid,))
        name, price, stock = cur.fetchone()
        if stock <= 0: return
        cur.execute("UPDATE products SET stock=stock-1 WHERE id=?", (pid,))
        cur.execute("INSERT INTO sales(product_id,product_name,price,qty,sale_date) VALUES(?,?,?,1,?)",
                    (pid, name, price, str(date.today())))
        conn.commit(); self.refresh(); self.check_low(pid)

    def remove(self, pid):
        cur.execute("UPDATE products SET stock=stock-1 WHERE id=? AND stock>0", (pid,))
        conn.commit(); self.refresh(); self.check_low(pid)

    def delete(self, pid):
        cur.execute("DELETE FROM products WHERE id=?", (pid,))
        conn.commit(); self.refresh()

    def item_sales(self, pid, name, today=False):
        if today:
            cur.execute("SELECT COALESCE(SUM(qty),0),COALESCE(SUM(price*qty),0) FROM sales WHERE sale_date=? AND (product_id=? OR (product_id IS NULL AND product_name=?))",
                        (str(date.today()), pid, name))
        else:
            cur.execute("SELECT COALESCE(SUM(qty),0),COALESCE(SUM(price*qty),0) FROM sales WHERE product_id=? OR (product_id IS NULL AND product_name=?)",
                        (pid, name))
        return cur.fetchone()

    def refresh(self):
        cur.execute("SELECT COALESCE(SUM(price*qty),0) FROM sales WHERE sale_date=?", (str(date.today()),))
        today = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(price*qty),0) FROM sales")
        self.total.text = f"Sales Today: P{today:.2f}\nAll Time Sales: P{cur.fetchone()[0]:.2f}"

        cur.execute("SELECT name,stock,initial_stock FROM products WHERE initial_stock>0")
        low = [(n, s) for n, s, i in cur.fetchall() if s <= i * LOW_PERCENT / 100]
        self.alert.text = "[color=ff0000][b]LOW STOCK: " + ", ".join(f"{n} ({s} left)" for n, s in low) + "[/b][/color]" if low else ""
        self.alert.height = 45 if low else 0

        self.list.clear_widgets()
        cur.execute("SELECT id,name,price,stock,initial_stock FROM products ORDER BY name")
        rows = cur.fetchall()
        if not rows:
            self.list.add_widget(Label(text="No products yet.", size_hint_y=None, height=40))
            return

        for pid, name, price, stock, initial in rows:
            initial = initial or stock
            tq, ta = self.item_sales(pid, name, True)
            aq, aa = self.item_sales(pid, name, False)
            warn = "\n[color=ff0000][b]LOW STOCK![/b][/color]" if initial and stock <= initial * LOW_PERCENT / 100 else ""
            pct = stock / initial * 100 if initial else 0
            safe = name.replace("[", "(").replace("]", ")")

            card = BoxLayout(orientation="vertical", size_hint_y=None, height=175, spacing=5)
            label = Label(text=f"{safe} | P{price:.2f} | Stock: {stock}/{initial} ({pct:.0f}%)\nSold Today: {tq} pcs = P{ta:.2f}\nTotal Sold: {aq} pcs = P{aa:.2f}{warn}",
                          size_hint_y=None, height=115, halign="left", valign="top", markup=True)
            label.bind(size=label.setter("text_size"))

            btns = BoxLayout(size_hint_y=None, height=50, spacing=5)
            sell = Button(text="SELL", disabled=stock <= 0)
            sell.bind(on_press=lambda b, p=pid: self.sell(p))
            rem = Button(text="-1", disabled=stock <= 0)
            rem.bind(on_press=lambda b, p=pid: self.remove(p))
            restock = Button(text="+ STOCK")
            restock.bind(on_press=lambda b, p=pid, n=name: self.restock_popup(p, n))
            dele = Button(text="DELETE")
            dele.bind(on_press=lambda b, p=pid: self.delete(p))
            btns.add_widget(sell); btns.add_widget(rem)
            btns.add_widget(restock); btns.add_widget(dele)

            card.add_widget(label); card.add_widget(btns)
            self.list.add_widget(card)

class StoreApp(App):
    def build(self): return Main()

if __name__ == "__main__":
    StoreApp().run()
