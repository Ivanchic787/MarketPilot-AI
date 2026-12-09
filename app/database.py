from pathlib import Path
import sqlite3

DB = Path(__file__).resolve().parent.parent / "data" / "marketpilot.db"

def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
          category TEXT DEFAULT '', stock INTEGER DEFAULT 0, min_stock INTEGER DEFAULT 5
        );
        CREATE TABLE IF NOT EXISTS offers(
          id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id),
          supplier_id INTEGER REFERENCES suppliers(id), price REAL NOT NULL,
          UNIQUE(product_id,supplier_id)
        );
        """)
        if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            db.executemany("INSERT INTO suppliers(name) VALUES(?)",
                           [("Альфа-Поставка",),("ТоргСнаб",),("Вектор",)])
            db.executemany("""INSERT INTO products(sku,name,category,stock,min_stock)
                              VALUES(?,?,?,?,?)""", [
                ("SKU-1001","Беспроводная мышь","Электроника",42,10),
                ("SKU-1002","Клавиатура механическая","Электроника",8,12),
                ("SKU-1003","USB-C кабель 2 м","Аксессуары",130,20),
                ("SKU-1004","Подставка для ноутбука","Аксессуары",4,8),
                ("SKU-1005","Веб-камера HD","Электроника",17,5),
                ("SKU-1006","Наушники закрытые","Электроника",0,6)])
            suppliers = [r[0] for r in db.execute("SELECT id FROM suppliers ORDER BY id")]
            products = [r[0] for r in db.execute("SELECT id FROM products ORDER BY id")]
            db.executemany("INSERT INTO offers(product_id,supplier_id,price) VALUES(?,?,?)", [
                (products[0],suppliers[0],890),(products[0],suppliers[1],920),
                (products[0],suppliers[2],875),(products[1],suppliers[0],3490),
                (products[1],suppliers[1],3290),(products[2],suppliers[0],390),
                (products[2],suppliers[2],420),(products[3],suppliers[1],1590),
                (products[3],suppliers[2],1490),(products[4],suppliers[0],2790),
                (products[4],suppliers[1],2890),(products[5],suppliers[2],4990)])
