import asyncio
import logging
import aiohttp
import nest_asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from google.colab import userdata

nest_asyncio.apply()

#Конфигурация
MODEL_NAME = "sberbank-ai/ru3Large_based_on_2"
HF_API_URL = f"https://api-inference.huggingface.co/models/{MODEL_NAME}"
CRYPTO_API_URL = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd"

try: #Замена токенов
    HF_TOKEN = userdata.get('Токен_HF') 
    TG_TOKEN = userdata.get('Токен_бота')
except:
    print("Ошибка: Проверьте токены в Secrets (ключик слева)!")

bot = Bot(token=TG_TOKEN)
dp = Dispatcher()

#Интерфейс
def get_main_menu():
    buttons = [
        [InlineKeyboardButton(text="🤖 Спросить ИИ", callback_data="ai_chat")],
        [InlineKeyboardButton(text="💰 Курс Криптовалют", callback_data="crypto_price")],
        [InlineKeyboardButton(text="ℹ️ О разработчике", callback_data="about_dev")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

#API
async def get_crypto_prices():
    async with aiohttp.ClientSession() as session:
        async with session.get(CRYPTO_API_URL) as resp:
            data = await resp.json()
            btc = data['bitcoin']['usd']
            eth = data['ethereum']['usd']
            return f"📊 Актуальные курсы:\nBitcoin: ${btc:,}\nEthereum: ${eth:,}"

async def query_ai(text):
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    prompt = f"Вопрос: {text}\nОтвет:"
    payload = {"inputs": prompt, "parameters": {"max_new_tokens": 100, "temperature": 0.7, "do_sample": True}}
    
    async with aiohttp.ClientSession() as session:
        async with session.post(HF_API_URL, headers=headers, json=payload) as resp:
            if resp.status == 200:
                result = await resp.json()
                res_text = result[0]['generated_text'].replace(prompt, "").strip()
                return res_text.split("Пользователь:")[0]
            return "ИИ сейчас занят, попробуйте немного позже."

#Логика бота
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        f"Здравствуйте, {message.from_user.first_name}! Я ваш многофункциональный ассистент.\nВыберите действие ниже:",
        reply_markup=get_main_menu()
    )

@dp.callback_query(F.data == "crypto_price")
async def crypto_handler(callback: types.CallbackQuery):
    price_text = await get_crypto_prices()
    await callback.message.answer(price_text)
    await callback.answer()

@dp.callback_query(F.data == "about_dev")
async def dev_handler(callback: types.CallbackQuery):
    await callback.message.answer("Разработчик бота: Александр (@Sashok454)\nСпециализация: Python & AI системы.")
    await callback.answer()

@dp.callback_query(F.data == "ai_chat")
async def ai_info_handler(callback: types.CallbackQuery):
    await callback.message.answer("Просто напишите мне любой вопрос, и я отвечу с помощью нейросети.")
    await callback.answer()

@dp.message()
async def handle_text(message: types.Message):
    await bot.send_chat_action(message.chat.id, action="typing")
    response = await query_ai(message.text)
    await message.reply(response)

#Запуск бота
async def main():
    print("Бот AlexDev запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    if loop.is_running():
        loop.create_task(main())
    else:
        loop.run_until_complete(main())