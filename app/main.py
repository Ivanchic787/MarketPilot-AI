from pathlib import Path
import csv, io, sqlite3
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .database import init_db, connect

BASE = Path(__file__).resolve().parent
app = FastAPI(title="MarketPilot AI", version="1.1")
app.mount("/static", StaticFiles(directory=BASE/"static"), name="static")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def home():
    return FileResponse(BASE/"static"/"index.html")

@app.get("/api/health")
def health():
    return {"status":"ok","app":"MarketPilot AI"}

@app.get("/api/dashboard")
def dashboard():
    with connect() as db:
        return {
          "products": db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
          "suppliers": db.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0],
          "offers": db.execute("SELECT COUNT(*) FROM offers").fetchone()[0],
          "low_stock": db.execute("SELECT COUNT(*) FROM products WHERE stock<=min_stock").fetchone()[0]
        }

@app.get("/api/products")
def products(search: str = ""):
    with connect() as db:
        rows=db.execute("""SELECT p.*, MIN(o.price) best_price, COUNT(o.id) supplier_count
          FROM products p LEFT JOIN offers o ON o.product_id=p.id
          WHERE p.name LIKE ? OR p.sku LIKE ? GROUP BY p.id ORDER BY p.id""",
          (f"%{search}%",f"%{search}%")).fetchall()
        return [dict(r) for r in rows]

@app.get("/api/suppliers")
def suppliers():
    with connect() as db:
        return [dict(r) for r in db.execute("""SELECT s.name,COUNT(o.id) offer_count
          FROM suppliers s LEFT JOIN offers o ON o.supplier_id=s.id
          GROUP BY s.id ORDER BY s.name""")]

@app.get("/api/prices")
def prices():
    with connect() as db:
        rows=db.execute("""SELECT p.sku,p.name product,s.name supplier,o.price
          FROM offers o JOIN products p ON p.id=o.product_id
          JOIN suppliers s ON s.id=o.supplier_id ORDER BY p.name,o.price""").fetchall()
    grouped={}
    for r in rows:
        x=dict(r); item=grouped.setdefault(x["sku"],{"sku":x["sku"],"product":x["product"],"offers":[]})
        item["offers"].append({"supplier":x["supplier"],"price":x["price"]})
    for item in grouped.values():
        vals=[x["price"] for x in item["offers"]]
        item["best_price"]=min(vals); item["spread"]=max(vals)-min(vals)
    return list(grouped.values())

@app.get("/api/alerts")
def alerts():
    with connect() as db:
        rows=db.execute("SELECT sku,name,stock,min_stock FROM products WHERE stock<=min_stock ORDER BY stock").fetchall()
        return [dict(r) for r in rows]

class NewProduct(BaseModel):
    sku: str = Field(min_length=2,max_length=40)
    name: str = Field(min_length=2,max_length=120)
    category: str = ""
    stock: int = Field(default=0,ge=0)
    min_stock: int = Field(default=5,ge=0)

@app.post("/api/products",status_code=201)
def add_product(p: NewProduct):
    try:
        with connect() as db:
            cur=db.execute("INSERT INTO products(sku,name,category,stock,min_stock) VALUES(?,?,?,?,?)",
                           (p.sku,p.name,p.category,p.stock,p.min_stock))
            return {"id":cur.lastrowid,"message":"Товар добавлен"}
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Этот SKU уже существует")

@app.post("/api/import")
async def import_csv(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(400,"Выберите CSV-файл")
    try:
        rows=csv.DictReader(io.StringIO((await file.read()).decode("utf-8-sig")))
        if not rows.fieldnames or not {"sku","supplier","price"}.issubset(rows.fieldnames):
            raise ValueError("Нужны колонки sku,supplier,price")
        updated=0; skipped=[]
        with connect() as db:
            for n,row in enumerate(rows,2):
                try:
                    sku=row["sku"].strip(); supplier=row["supplier"].strip()
                    price=float(row["price"].replace(",","."))
                    if price<0 or not sku or not supplier: raise ValueError()
                    product=db.execute("SELECT id FROM products WHERE sku=?",(sku,)).fetchone()
                    if not product:
                        skipped.append({"line":n,"reason":f"SKU {sku} не найден"}); continue
                    db.execute("INSERT OR IGNORE INTO suppliers(name) VALUES(?)",(supplier,))
                    sid=db.execute("SELECT id FROM suppliers WHERE name=?",(supplier,)).fetchone()[0]
                    db.execute("""INSERT INTO offers(product_id,supplier_id,price) VALUES(?,?,?)
                      ON CONFLICT(product_id,supplier_id) DO UPDATE SET price=excluded.price""",
                      (product["id"],sid,price))
                    updated+=1
                except (ValueError,KeyError):
                    skipped.append({"line":n,"reason":"Некорректная строка или цена"})
        return {"updated":updated,"skipped":skipped}
    except UnicodeDecodeError:
        raise HTTPException(400,"Не удалось прочитать CSV. Сохраните файл в UTF-8.")
    except ValueError as e:
        raise HTTPException(400,str(e))
