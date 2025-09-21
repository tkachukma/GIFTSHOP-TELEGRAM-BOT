import asyncio
import httpx
from aiogram import Bot, Dispatcher, types, BaseMiddleware
from aiogram.filters import Command, StateFilter
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import math
import time

from dotenv import load_dotenv
import os

# ----- /Anti-Spam -----
class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, min_interval: float = 1.0):
        super().__init__()
        self.min_interval = min_interval
        self.last_action = {}

    async def __call__(self, handler, event, data):
        user_id = getattr(event.from_user, "id", None)
        if not user_id:
            return await handler(event, data)

        now = time.time()
        last = self.last_action.get(user_id, 0)

        if now - last < self.min_interval:
            # Если слишком быстро — предупреждаем и игнорим
            if hasattr(event, "answer"):
                try:
                    # await event.answer("⚠️ Слишком часто!")
                    await send_temp_message(event.bot, event.chat.id, "⚠️ Слишком часто!", timeout=1)
                except:
                    pass
            return 

        self.last_action[user_id] = now
        return await handler(event, data)
# ----- Anti-Spam/ -----

load_dotenv()

API_URL = os.getenv("API_URL") #fast-api local host url
BOT_TOKEN = os.getenv("BOT_TOKEN") #you can get it form @botfather in tg

CART_PAGE_SIZE = 4
NEXT_BTN = "Далее ➡️"
BACK_BTN = "⬅️ Назад"
BACK_TO_MENU_BTN = "⬅️ В главное меню"
CATALOG_BTN = "🛍 Список товаров"
CART_BTN = "🛒 Корзина"
BIN_CART_BTN = "🗑 Очистить корзину"
EDIT_CART_BTN = "✏️ Редактировать корзину"


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

USER_STATE: dict[int, dict] = {}
class UserStates(StatesGroup):
    MAIN_MENU = State()
    CATALOG = State()
    CART = State()
    CART_EDIT = State()

async def back_to_menu(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.MAIN_MENU)
    await message.answer("Вы в главном меню:", reply_markup=main_kb)


async def send_temp_message(bot: Bot, chat_id: int, text: str, timeout: int = 2):
    """
    :param bot: bot object (self.bot or message.bot)
    :param chat_id: chat ID
    :param text: text in the message
    :param timeout: message delete delay
    """
    msg = await bot.send_message(chat_id, text)

    async def _deleter():
        await asyncio.sleep(timeout)
        try:
            await msg.delete()
        except Exception:
            pass

    asyncio.create_task(_deleter())


async def fetch_products(client):
    resp = await client.get(f"{API_URL}/products/")
    resp.raise_for_status()
    return resp.json()


def slice_page(items, page, page_size=CART_PAGE_SIZE):
    start = page * page_size
    end = start + page_size
    return items[start:end], math.ceil(len(items) / page_size)


def build_catalog_keyboard(user_id: int, products: list, page: int, total_pages: int):
    page_items, _ = slice_page(products, page)
    btn_map = {}
    rows = []

    for idx, p in enumerate(page_items, start=1):
        label = f"{page * CART_PAGE_SIZE + idx}. {p['title']}"[:48]  # на всякий ограничим длину
        btn_map[label] = p["id"]
        rows.append([KeyboardButton(text=label)])

    # ----- PAGE NAVIGATION BUTTONS -----
    if page < total_pages - 1 and page == 0:
        rows.append([KeyboardButton(text="-----"), KeyboardButton(text=f'Страница: {page + 1}'), KeyboardButton(text=NEXT_BTN)])
    elif page < total_pages - 1 and page > 0:
        rows.append([KeyboardButton(text=BACK_BTN), KeyboardButton(text=f'Страница: {page + 1}'), KeyboardButton(text=NEXT_BTN)])
    elif page == total_pages -1 and page > 0:
        rows.append([KeyboardButton(text=BACK_BTN), KeyboardButton(text=f'Страница: {page + 1}'), KeyboardButton(text="-----")])

    # ----- BASIC BUTTONS -----
    rows.append([KeyboardButton(text=BACK_TO_MENU_BTN), KeyboardButton(text=CART_BTN)])

    # Сохраним соответствие кнопок текущей страницы
    USER_STATE[user_id] = {"page": page, "buttons": btn_map}

    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

async def render_catalog_page(message, page: int = 0):
    user_id = message.from_user.id
    async with httpx.AsyncClient() as client:
        products = await fetch_products(client)

    total = len(products)
    if total == 0:
        await message.answer("Каталог пуст 😢")
        return

    page_items, total_pages = slice_page(products, page)
    kb = build_catalog_keyboard(user_id, products, page, total_pages)

    shown_so_far = page * CART_PAGE_SIZE + len(page_items)
    page_text = f"Страница №{page+1} (показано {shown_so_far} из {total} товаров)"
    # Покажем список и пейджер-текст
    lines = [f"📦 Доступные товары:"]
    for p in page_items:
        lines.append(f"- {p['title']} ({p['price_cents']/100:.2f}£)")
    lines.append("")
    lines.append(page_text)

    if shown_so_far > total or shown_so_far <= 0:
        await send_temp_message(message.bot, message.chat.id, "⚠️ Ошибка при загрузке страницы каталога", timeout=3)
    else:
        await message.answer("\n".join(lines), reply_markup=kb)


async def build_cart_keyboard(user_id: int, page: int = 0):
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_URL}/cart/{user_id}")
        cart = resp.json()

    if not cart:
        return None, []

    CART_PAGE_SIZE = 4
    start = page * CART_PAGE_SIZE
    end = start + CART_PAGE_SIZE
    page_items = cart[start:end]

    rows = []
    async with httpx.AsyncClient() as client:
        for item in page_items:
            prod_resp = await client.get(f"{API_URL}/products/{item['product_id']}")
            if prod_resp.status_code == 200:
                product = prod_resp.json()
                rows.append([KeyboardButton(text=f"ID: {product['id']}. Product: {product['title']}")])
            else:
                rows.append([KeyboardButton(text=f"❓ Unknown ID {item['product_id']}")])

    nav_row = []
    if page > 0:
        nav_row.append(KeyboardButton(text="◀️ Назад страница"))
    if end < len(cart):
        nav_row.append(KeyboardButton(text="Далее ▶️"))
    if nav_row:
        rows.append(nav_row)

    rows.append([KeyboardButton(text="⬅️ Назад")])  # возврат в меню корзины

    kb = ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
    return kb, page_items


def product_inline_kb(product_id: int):
    return InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="➖", callback_data=f"decrease:{product_id}"),
            InlineKeyboardButton(text="❌", callback_data=f"remove:{product_id}"),
            InlineKeyboardButton(text="➕", callback_data=f"increase:{product_id}")
        ]
    ]
)





# KEYBOARDS ---------
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=CATALOG_BTN)],
        [KeyboardButton(text=CART_BTN)],
        [KeyboardButton(text="⭐ Избранное")]
    ],
    resize_keyboard=True
)

cart_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=EDIT_CART_BTN)],
        [KeyboardButton(text=BIN_CART_BTN)],
        [
            KeyboardButton(text=BACK_BTN),
            KeyboardButton(text="💳 Перейти к оплате")
        ]
    ],
    resize_keyboard=True
)

edit_cart_kb = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text=BACK_BTN),
            KeyboardButton(text=CART_BTN)
        ]
    ],
    resize_keyboard=True
)

# ---------------

# --- /start ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.MAIN_MENU)
    await message.answer("👋 Привет! Я ShopBot. Используй команду /products или кнопки ниже чтобы посмотреть каталог.", reply_markup=main_kb)
# ---------------

# --- /catalog ---
@dp.message(UserStates.MAIN_MENU, lambda m: m.text == CATALOG_BTN)
async def handle_catalog_btn(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.CATALOG)
    await render_catalog_page(message, page=0)

# @dp.message(UserStates.MAIN_MENU, Command("products")) # API TESTING ---
# async def cmd_products(message: types.Message):
#     async with httpx.AsyncClient() as client:
#         resp = await client.get(f"{API_URL}/products/")
    
#     if resp.status_code != 200:
#         await message.answer(f"⚠️ Ошибка API: {resp.status_code}")
#         return
    
#     try:
#         products = resp.json()
#     except Exception:
#         await message.answer("⚠️ Ошибка: сервер вернул не-JSON ответ")
#         return

#     if not products:
#         await message.answer("Каталог пуст 😢")
#     else:
#         text = "📦 Доступные товары:\n"
#         for p in products:
#             text += f"- {p['title']} ({p['price_cents']/100:.2f}£)\n"
#         await message.answer(text)
# ---------------

# --- CATALOG /next ---
@dp.message(UserStates.CATALOG, lambda m: m.text == NEXT_BTN)
async def handle_next_catalog(message: types.Message):
    user_id = message.from_user.id
    state = USER_STATE.get(user_id, {"page": 0, "buttons": {}})
    next_page = state["page"] + 1
    await render_catalog_page(message, page=next_page)
# ---------------

# --- CATALOG /back ---
@dp.message(UserStates.CATALOG, lambda m: m.text == BACK_BTN)
async def handle_back_catalog(message: types.Message):
    user_id = message.from_user.id
    state = USER_STATE.get(user_id, {"page": 0, "buttons": {}})
    next_page = state["page"] - 1
    await render_catalog_page(message, page=next_page)
# ---------------

@dp.message(UserStates.CATALOG, lambda m: m.text == BACK_TO_MENU_BTN)
async def back_to_menu_catalog(message: types.Message, state: FSMContext):
    await back_to_menu(message, state)




# --- /cart ---
@dp.message(lambda m: m.text == CART_BTN)
async def show_cart(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.CART)
    await cmd_cart(message, state)  # вызываем ту же функцию, что и на /cart

@dp.message(Command("cart"))  # API TESTING ---
async def cmd_cart(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_URL}/cart/{user_id}")
        cart = resp.json()

    if not cart:
        await state.set_state(UserStates.MAIN_MENU)
        await message.answer("🛒 Корзина пуста", reply_markup=main_kb)
        return
    
    text = "🛒 Ваша корзина:\n"
    async with httpx.AsyncClient() as client:
        for item in cart:
            prod_resp = await client.get(f"{API_URL}/products/{item['product_id']}")
            if prod_resp.status_code == 200:
                product = prod_resp.json()
                text += f"- {product['title']} x {item['quantity']}\n"
            else:
                text += f"Error: Item not found"
    
    await state.set_state(UserStates.CART)
    await message.answer(text, reply_markup=cart_menu_kb)
# ---------------

# --- delete /cart ---
@dp.message(UserStates.CART, lambda m: m.text == BIN_CART_BTN)
async def clear_cart(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    async with httpx.AsyncClient() as client:
        resp = await client.delete(f"{API_URL}/cart/{user_id}")

    if resp.status_code == 200:
        await message.answer("🧹 Корзина очищена!", reply_markup=cart_menu_kb)
    else:
        await message.answer("⚠️ Ошибка при очистке корзины", reply_markup=cart_menu_kb)
# ---------------


@dp.message(UserStates.CART, lambda m: m.text == EDIT_CART_BTN)
async def edit_cart_menu(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    kb, page_items = await build_cart_keyboard(user_id, page=0)
    if not page_items:
        await message.answer("Корзина пуста 😢", reply_markup=cart_menu_kb)
        return

    await message.answer(
        "Выберите продукт который хотите редактировать 👇",
        reply_markup=kb
    )
    await state.set_state(UserStates.CART_EDIT)
    # сохраним инфу для пагинации
    await state.update_data(edit_page=0)


@dp.message(UserStates.CART, lambda m: m.text == BACK_BTN)
async def cmd_menu(message: types.Message, state: FSMContext):
    await back_to_menu(message, state)

@dp.message(UserStates.CART, lambda m: m.text == BACK_TO_MENU_BTN)
async def back_to_menu_cart(message: types.Message, state: FSMContext):
    await back_to_menu(message, state)



@dp.message(UserStates.CART_EDIT)
async def choose_product_to_edit(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user_data = await state.get_data()

    # Downloading the Cart
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_URL}/cart/{user_id}")
        cart = resp.json()

    if message.text == BACK_BTN:
        await cmd_cart(message, state)
        return

    if message.text in (BACK_TO_MENU_BTN):
        await back_to_menu(message, state)
        return

    if message.text.startswith("ID:"): # Request validation
        product_id = int(message.text.split()[1].strip("."))
    else:
        return

    item = next((i for i in cart if i["product_id"] == product_id), None) # Product validation - user's cart
    if not item:
        await message.answer("⚠️ Этот продукт не найден в корзине")
        return

    
    async with httpx.AsyncClient() as client: # Product validation - catalog
        prod_resp = await client.get(f"{API_URL}/products/{product_id}")
        if prod_resp.status_code != 200:
            await message.answer("⚠️ Продукт не найден в базе")
            return
        product = prod_resp.json()

    # Inline-кнопки
    await message.answer(
        f"Выбранный продукт: {product['title']} (x{item['quantity']})",
        reply_markup=product_inline_kb(product_id)
    )

    # Меняем reply-клавиатуру → только кнопка «⬅️ Назад»
    back_kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BACK_BTN)]],
        resize_keyboard=True
    )
    await message.answer("Выберите действие 👆", reply_markup=back_kb)

# @dp.message(UserStates.CART_EDIT, lambda m: m.text == BACK_BTN)
# async def cart_edit_back_button(message: types.Message, state: FSMContext):


# --- back to /menu ---
# @dp.message(StateFilter([UserStates.CART, UserStates.CATALOG]), lambda m: m.text == BACK_TO_MENU_BTN)
# async def back_to_menu(message: types.Message, state: FSMContext):
#     await state.set_state(UserStates.MAIN_MENU)
#     await message.answer("Вы в главном меню:", reply_markup=main_kb)
# ---------------

# ---------------------- IN-LINE BUTTONS ----------------------------
@dp.callback_query(lambda c: c.data.startswith("increase:"))
async def increase_item(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    payload = {"user_id": user_id, "product_id": product_id, "quantity": 1}
    async with httpx.AsyncClient() as client:
        await client.post(f"{API_URL}/cart/", json=payload)

    await callback.answer("➕ Добавлено")
    await callback.message.edit_text(f"{callback.message.text}\n(Количество увеличено)")
    

@dp.callback_query(lambda c: c.data.startswith("decrease:"))
async def decrease_item(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    # Достаём текущий элемент
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_URL}/cart/{user_id}")
        cart = resp.json()

    item = next((i for i in cart if i["product_id"] == product_id), None)
    if item and item["quantity"] > 1:
        # уменьшаем на 1
        payload = {"user_id": user_id, "product_id": product_id, "quantity": -1}
        async with httpx.AsyncClient() as client:
            await client.post(f"{API_URL}/cart/", json=payload)

        await callback.answer("➖ Уменьшено")
        await callback.message.edit_text(f"{callback.message.text}\n(Количество уменьшено)")
    else:
        await callback.answer("⚠️ Минимум 1")
    

@dp.callback_query(lambda c: c.data.startswith("remove:"))
async def remove_item(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    # Находим cart_item по product_id
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_URL}/cart/{user_id}")
        cart = resp.json()

    item = next((i for i in cart if i["product_id"] == product_id), None)
    if item:
        async with httpx.AsyncClient() as client:
            await client.delete(f"{API_URL}/cart/item/{item['id']}")

        await callback.answer("❌ Удалено")
        await callback.message.edit_text(f"{callback.message.text}\n(Продукт удалён)")
    else:
        await callback.answer("⚠️ Не найден")
# --------------------------------------------------

# --- Waiting For User Response in /cataog ---
@dp.message(UserStates.CATALOG)
async def handle_dynamic_buttons(message: types.Message):
    text = (message.text or "").strip()
    user_id = message.from_user.id

    # Служебные кнопки мы уже обработали отдельными хендлерами
    if text in (CATALOG_BTN, CART_BTN, BACK_TO_MENU_BTN, NEXT_BTN, BACK_BTN):
        return  # игнор, чтобы не дублировать логику

    state = USER_STATE.get(user_id)
    if not state:
        return  # нет состояния — ничего не делаем

    product_id = state["buttons"].get(text)
    if not product_id:
        return  # нажали что-то неизвестное для текущей страницы
    
    async with httpx.AsyncClient() as client:
        product_resp = await client.get(f"{API_URL}/products/{product_id}")
        if product_resp.status_code != 200:
            await message.answer("Ошибка: выбранный продукт не найден. Попробуйте выбрать другой продукт или свяжитесь с тех. поддержкой.")
            return
        
    # Добавляем товар в корзину
    payload = {"user_id": user_id, "product_id": product_id, "quantity": 1}
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{API_URL}/cart/", json=payload)

    if resp.status_code == 200:
        await message.answer("✅ Добавлено в корзину")
    else:
        await message.answer("⚠️ Не удалось добавить в корзину")

    # Остаёмся на той же странице каталога (можно сразу перерисовать её)
    await render_catalog_page(message, page=state["page"])
# -----------------------------------------




async def main():
    dp.message.middleware(AntiSpamMiddleware(min_interval=0.5))       # для сообщений
    dp.callback_query.middleware(AntiSpamMiddleware(min_interval=0.3))  # для inline-кнопок
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())