import sqlalchemy

# те же настройки, что и в main.py
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/shopbot"
engine = sqlalchemy.create_engine(DATABASE_URL)
metadata = sqlalchemy.MetaData()

# описание таблицы должно совпадать с main.py
products = sqlalchemy.Table(
    "products",
    metadata,
    sqlalchemy.Column("id", sqlalchemy.Integer, primary_key=True),
    sqlalchemy.Column("sku", sqlalchemy.String, unique=True),
    sqlalchemy.Column("title", sqlalchemy.String),
    sqlalchemy.Column("description", sqlalchemy.String),
    sqlalchemy.Column("price_cents", sqlalchemy.Integer),
)

# подключаемся к базе
with engine.connect() as conn:
    # добавляем товары
    conn.execute(products.insert(), [
        {"sku": "SKU-001", "title": "T-Shirt", "description": "Cool cotton t-shirt", "price_cents": 1999},
        {"sku": "SKU-002", "title": "Mug", "description": "Coffee mug with logo", "price_cents": 799},
        {"sku": "SKU-003", "title": "Sticker Pack", "description": "Set of 10 stickers", "price_cents": 299},
    ])
    conn.commit()

print("✅ Seed completed! Products inserted.")