"""
D-Cookie Bot for Bale
Two products:
- Mini New York Cookie
- Mini Double Chocolate Cookie

Prices are intentionally left empty for now.

How to use:
1) Install Python 3.9+
2) Install requests:
   pip install requests
3) Put your Bale bot token in BALE_BOT_TOKEN below
4) Run:
   python d_cookie_bot.py

IMPORTANT:
- Never send your bot token to anyone.
- This version uses Bale's Bot API style endpoints and long polling.
- If your Bale bot account exposes a different API base URL/version, change BALE_API_BASE.
"""

import time
import requests
import os
# =========================
# SETTINGS
# =========================

BALE_BOT_TOKEN = os.getenv("BALE_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")
# Bale Bot API base
BALE_API_BASE = "https://tapi.bale.ai/bot"

# Product prices: leave as None until you decide.
PRODUCTS = {
    "newyork": {
        "name": "🍪 مینی کوکی نیویورکی",
        "price": None,
    },
    "double": {
        "name": "🍫 مینی کوکی دبل چاکلت",
        "price": None,
    },
}

# =========================
# SIMPLE USER STATE
# =========================

users = {}
next_order_number = 1001


def api(method, payload=None):
    """Call Bale Bot API."""
    url = f"{BALE_API_BASE}{BALE_BOT_TOKEN}/{method}"
    response = requests.post(url, json=payload or {}, timeout=40)
    response.raise_for_status()
    return response.json()


def send_message(chat_id, text, keyboard=None):
    payload = {
        "chat_id": chat_id,
        "text": text,
    }

    if keyboard:
        payload["reply_markup"] = {
            "keyboard": keyboard,
            "resize_keyboard": True,
        }

    return api("sendMessage", payload)


def main_keyboard():
    return [
        ["🛒 ثبت سفارش"],
        ["📋 مشاهده منو", "📦 پیگیری سفارش"],
        ["☎️ ارتباط با ما"],
    ]


def product_keyboard():
    return [
        [PRODUCTS["newyork"]["name"]],
        [PRODUCTS["double"]["name"]],
        ["🔙 بازگشت"],
    ]


def quantity_keyboard():
    return [
        ["1", "2", "4"],
        ["6", "12"],
        ["🔙 بازگشت"],
    ]


def user_state(chat_id):
    if chat_id not in users:
        users[chat_id] = {
            "step": "menu",
            "cart": [],
            "name": "",
            "phone": "",
            "address": "",
            "tracking_code": "",
        }
    return users[chat_id]


def money(value):
    if value is None:
        return "فعلاً تعیین نشده"
    return f"{value:,} تومان"


def cart_text(state):
    if not state["cart"]:
        return "🛒 سبد خرید شما خالی است."

    lines = ["🛒 سبد خرید شما", ""]
    total = 0
    has_price = True

    for item in state["cart"]:
        product = PRODUCTS[item["product"]]
        qty = item["quantity"]
        lines.append(f"{product['name']} × {qty}")

        if product["price"] is None:
            has_price = False
        else:
            total += product["price"] * qty

    lines.append("")
    if has_price:
        lines.append(f"💰 مبلغ محصولات: {money(total)}")
    else:
        lines.append("💰 مبلغ نهایی: بعد از تعیین قیمت محاسبه می‌شود.")

    return "\n".join(lines)


def start(chat_id):
    state = user_state(chat_id)
    state["step"] = "menu"

    text = (
        "🍪 به D-Cookie خوش اومدی! 🤎\n\n"
        "اینجا می‌تونی به‌راحتی کوکی مورد علاقه‌ات رو انتخاب کنی "
        "و سفارشت رو ثبت کنی.\n\n"
        "یکی از گزینه‌های زیر رو انتخاب کن 👇"
    )
    send_message(chat_id, text, main_keyboard())


def show_menu(chat_id):
    text = "📋 منوی D-Cookie\n\n"

    for product in PRODUCTS.values():
        text += f"{product['name']}\n"
        text += f"قیمت: {money(product['price'])}\n\n"

    send_message(chat_id, text, main_keyboard())


def begin_order(chat_id):
    state = user_state(chat_id)
    state["step"] = "choose_product"

    send_message(
        chat_id,
        "🍪 لطفاً کوکی موردنظرت رو انتخاب کن:",
        product_keyboard(),
    )


def choose_product(chat_id, product_key):
    state = user_state(chat_id)
    state["pending_product"] = product_key
    state["step"] = "choose_quantity"

    product = PRODUCTS[product_key]

    send_message(
        chat_id,
        f"{product['name']} انتخاب شد. 🍪\n\n"
        "لطفاً تعداد رو انتخاب کن:",
        quantity_keyboard(),
    )


def add_to_cart(chat_id, quantity):
    state = user_state(chat_id)
    product_key = state.get("pending_product")

    if not product_key:
        begin_order(chat_id)
        return

    state["cart"].append({
        "product": product_key,
        "quantity": quantity,
    })

    state["pending_product"] = None
    state["step"] = "after_product"

    send_message(
        chat_id,
        "✅ به سبد خرید اضافه شد.\n\n"
        "می‌خوای محصول دیگه‌ای هم اضافه کنی؟",
        [
            ["➕ افزودن کوکی دیگر"],
            ["🛒 مشاهده سبد"],
            ["✅ ادامه ثبت سفارش"],
        ],
    )


def show_cart(chat_id):
    state = user_state(chat_id)

    send_message(
        chat_id,
        cart_text(state),
        [
            ["➕ افزودن کوکی دیگر"],
            ["✏️ ویرایش سبد"],
            ["✅ ادامه ثبت سفارش"],
        ],
    )


def ask_name(chat_id):
    state = user_state(chat_id)

    if not state["cart"]:
        send_message(chat_id, "🛒 سبد خرید شما خالی است.", main_keyboard())
        return

    state["step"] = "name"
    send_message(chat_id, "👤 لطفاً نام و نام خانوادگی خودتون رو وارد کنید:")


def ask_phone(chat_id):
    state = user_state(chat_id)
    state["step"] = "phone"
    send_message(chat_id, "📱 لطفاً شماره تماس خودتون رو وارد کنید:")


def ask_address(chat_id):
    state = user_state(chat_id)
    state["step"] = "address"
    send_message(chat_id, "📍 لطفاً آدرس دقیق دریافت سفارش رو وارد کنید:")


def final_confirmation(chat_id):
    state = user_state(chat_id)

    text = (
        "🍪 خلاصه سفارش\n\n"
        f"{cart_text(state)}\n\n"
        f"👤 نام: {state['name']}\n"
        f"📱 شماره: {state['phone']}\n"
        f"📍 آدرس: {state['address']}\n\n"
        "آیا اطلاعات سفارش صحیح است؟"
    )

    send_message(
        chat_id,
        text,
        [
            ["✅ ثبت سفارش"],
            ["✏️ ویرایش اطلاعات", "❌ لغو"],
        ],
    )


def create_order(chat_id):
    global next_order_number

    state = user_state(chat_id)
    code = f"{next_order_number}"
    next_order_number += 1

    state["tracking_code"] = code
    state["step"] = "menu"

    # پیام به مشتری
    send_message(
        chat_id,
        f"🎉 سفارشت با موفقیت ثبت شد!\n\n"
        f"🆔 کد سفارش: #{code}\n\n"
        "سفارش شما ثبت شد و برای آماده‌سازی بررسی می‌شود. ❤️",
        main_keyboard(),
    )

    # متن سفارش برای ادمین
    order_text = (
        "🛍️ سفارش جدید D-Cookie\n\n"
        f"🆔 کد سفارش: #{code}\n"
        f"👤 نام: {state['name']}\n"
        f"📱 تلفن: {state['phone']}\n"
        f"📍 آدرس: {state['address']}\n\n"
        "🍪 سفارش:\n"
        f"{cart_text(state)}"
    )

    # ارسال سفارش به ادمین
    if ADMIN_CHAT_ID:
        send_message(
            ADMIN_CHAT_ID,
            order_text,
        )

    # نمایش سفارش در لاگ
    print("\n========== NEW ORDER ==========")
    print(order_text)
    print("================================\n")

def handle_message(message):
    if not message:
        return

    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "")

    print("USER CHAT ID:", chat_id)

    if chat_id is None:
        return

    state = user_state(chat_id)

    # Global commands
    if text == "/start":
        start(chat_id)
        return

    if text == "🔙 بازگشت":
        start(chat_id)
        return

    # Main menu
    if text == "🛒 ثبت سفارش":
        begin_order(chat_id)
        return

    if text == "📋 مشاهده منو":
        show_menu(chat_id)
        return

    if text == "📦 پیگیری سفارش":
        state["step"] = "tracking"
        send_message(
            chat_id,
            "📦 لطفاً کد سفارش خود را وارد کنید:",
        )
        return

    if text == "☎️ ارتباط با ما":
        send_message(
            chat_id,
            "☎️ برای ارتباط با فروشنده، پیام خود را ارسال کنید.",
            main_keyboard(),
        )
        return

    # Product selection
    if text == PRODUCTS["newyork"]["name"]:
        choose_product(chat_id, "newyork")
        return

    if text == PRODUCTS["double"]["name"]:
        choose_product(chat_id, "double")
        return

    # Quantity
    if state["step"] == "choose_quantity":
        if text.isdigit() and int(text) > 0:
            add_to_cart(chat_id, int(text))
            return

    # After adding product
    if text == "➕ افزودن کوکی دیگر":
        begin_order(chat_id)
        return

    if text == "🛒 مشاهده سبد":
        show_cart(chat_id)
        return

    if text == "✏️ ویرایش سبد":
        # Simple first version: start a new selection.
        state["cart"] = []
        begin_order(chat_id)
        return

    if text == "✅ ادامه ثبت سفارش":
        ask_name(chat_id)
        return

    # Customer information
    if state["step"] == "name":
        state["name"] = text.strip()
        ask_phone(chat_id)
        return

    if state["step"] == "phone":
        state["phone"] = text.strip()
        ask_address(chat_id)
        return

    if state["step"] == "address":
        state["address"] = text.strip()
        state["step"] = "confirmation"
        final_confirmation(chat_id)
        return

    # Final confirmation
    if text == "✏️ ویرایش اطلاعات":
        ask_name(chat_id)
        return

    if text == "❌ لغو":
        state["cart"] = []
        state["step"] = "menu"
        send_message(
            chat_id,
            "❌ سفارش لغو شد.",
            main_keyboard(),
        )
        return

    if text == "✅ ثبت سفارش" and state["step"] == "confirmation":
        create_order(chat_id)
        return

    # Tracking
    if state["step"] == "tracking":
        code = text.strip().replace("#", "")
        if code == state.get("tracking_code"):
            send_message(
                chat_id,
                f"📦 سفارش #{code}\n\n"
                "وضعیت: ثبت شده و در انتظار آماده‌سازی.",
                main_keyboard(),
            )
        else:
            send_message(
                chat_id,
                "کد سفارش پیدا نشد یا مربوط به این گفتگو نیست.",
                main_keyboard(),
            )
        state["step"] = "menu"
        return

    send_message(
        chat_id,
        "از گزینه‌های موجود استفاده کن یا /start رو بزن. 🍪",
        main_keyboard(),
    )


def main():
    if not BALE_BOT_TOKEN:
        raise SystemExit(
            "متغیر محیطی BALE_BOT_TOKEN تنظیم نشده است."
        )

    print("D-Cookie Bot is running...")

    offset = 0

    while True:
        try:
            result = api(
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": 30,
                },
            )

            updates = result.get("result", [])

            for update in updates:
                offset = update.get("update_id", offset) + 1
                handle_message(update.get("message"))

        except requests.RequestException as exc:
            print("Network/API error:", exc)
            time.sleep(3)

        except KeyboardInterrupt:
            print("\nBot stopped.")
            break

        except Exception as exc:
            print("Unexpected error:", exc)
            time.sleep(2)


if __name__ == "__main__":
    main()
