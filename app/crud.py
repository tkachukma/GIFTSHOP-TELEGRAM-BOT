from .db import database
from .models import orders, order_items, cart_items, products

# --- СОЗДАНИЕ ЗАКАЗА ---
async def create_order(user_id: int):
    # Получаем все товары из корзины
    cart_query = cart_items.select().where(cart_items.c.user_id == user_id)
    cart = await database.fetch_all(cart_query)
    if not cart:
        return None  # корзина пустая
    
    # Считаем сумму
    total_price = 0
    for item in cart:
        # Берем цену товара из таблицы products
        product_query = products.select().where(products.c.id == item["product_id"])
        product = await database.fetch_one(product_query)
        total_price += product["price_cents"] * item["quantity"]

    # Создаем заказ
    order_query = orders.insert().values(user_id=user_id, total_price=total_price)
    order_id = await database.execute(order_query)

    # Создаем позиции заказа
    for item in cart:
        product_query = products.select().where(products.c.id == item["product_id"])
        product = await database.fetch_one(product_query)
        order_item_query = order_items.insert().values(
            order_id=order_id,
            product_id=item["product_id"],
            quantity=item["quantity"],
            price_cents=product["price_cents"]
        )
        await database.execute(order_item_query)

    # Очищаем корзину
    delete_cart = cart_items.delete().where(cart_items.c.user_id == user_id)
    await database.execute(delete_cart)

    return order_id

# --- СПИСОК ЗАКАЗОВ ПОЛЬЗОВАТЕЛЯ ---
async def get_orders(user_id: int):
    query = orders.select().where(orders.c.user_id == user_id)
    return await database.fetch_all(query)

# --- ДЕТАЛИ КОНКРЕТНОГО ЗАКАЗА ---
async def get_order(order_id: int):
    # Получаем заказ
    order_query = orders.select().where(orders.c.id == order_id)
    order = await database.fetch_one(order_query)
    if not order:
        return None

    # Получаем товары заказа
    items_query = order_items.select().where(order_items.c.order_id == order_id)
    items = await database.fetch_all(items_query)

    return {**order, "items": items}





async def get_products():
    query = products.select()
    return await database.fetch_all(query)

async def get_product(product_id: int):
    query = products.select().where(products.c.id == product_id)
    return await database.fetch_one(query)

async def create_product(product):
    query = products.insert().values(**product.dict())
    product_id = await database.execute(query)
    return {**product.dict(), "id": product_id}

async def delete_product(product_id: int):
    """
    Delete a product by id. Returns True if a row was deleted, False if the product did not exist.
    """
    # Сначала проверим, есть ли такой продукт
    select_q = products.select().where(products.c.id == product_id)
    existing = await database.fetch_one(select_q)
    if not existing:
        return False

    # Выполним удаление
    delete_q = products.delete().where(products.c.id == product_id)
    await database.execute(delete_q)
    return True

async def update_product(product_id: int, product):
    """
    Обновляет продукт по id. Возвращает обновлённый продукт или None, если не найден.
    """
    select_q = products.select().where(products.c.id == product_id)
    existing = await database.fetch_one(select_q)
    if not existing:
        return None

    update_q = (
        products.update()
        .where(products.c.id == product_id)
        .values(**product.dict())
    )
    await database.execute(update_q)

    # Вернём обновлённые данные
    return {**product.dict(), "id": product_id}



async def add_to_cart(item):
    # Проверим, есть ли уже такой продукт в корзине у пользователя
    select_q = cart_items.select().where(
        (cart_items.c.user_id == item.user_id) &
        (cart_items.c.product_id == item.product_id)
    )
    existing = await database.fetch_one(select_q)

    if existing:
        # Увеличиваем quantity
        new_quantity = existing["quantity"] + item.quantity
        update_q = cart_items.update().where(cart_items.c.id == existing["id"]).values(quantity=new_quantity)
        await database.execute(update_q)
        return {**item.dict(), "id": existing["id"], "quantity": new_quantity}
    else:
        # Создаем новую запись
        query = cart_items.insert().values(**item.dict())
        new_id = await database.execute(query)
        return {**item.dict(), "id": new_id}

async def get_cart(user_id: int):
    query = cart_items.select().where(cart_items.c.user_id == user_id)
    return await database.fetch_all(query)

async def remove_from_cart(item_id: int):
    select_q = cart_items.select().where(cart_items.c.id == item_id)
    existing = await database.fetch_one(select_q)
    if not existing:
        return False

    delete_q = cart_items.delete().where(cart_items.c.id == item_id)
    await database.execute(delete_q)
    return True