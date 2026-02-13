import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile
from aiocryptopay import AioCryptoPay, Networks
from aiogram.exceptions import TelegramBadRequest, TelegramAPIError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TG_TOKEN = '8577670166:AAG4qvZhscztfvRuZGdLoqhrhNI2WzE61AQ'
CRYPTO_TOKEN = '528258:AAVh6KxgRDh9Ztw0EsRBC3tzN5E6cz5mMEM'

PRICE_1 = 200
PRICE_2 = 250

bot = Bot(token=TG_TOKEN)
dp = Dispatcher()
crypto = AioCryptoPay(token=CRYPTO_TOKEN, network=Networks.MAIN_NET)

REQUIRED_FILE = "luluboxsuper-2.1.1-(support-GameGuardian).apk"
if not os.path.exists(REQUIRED_FILE):
    logger.error(f"КРИТИЧЕСКАЯ ОШИБКА: Файл {REQUIRED_FILE} не найден!")

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text=f"💳 Обход ЧСП ({PRICE_1}₽)", callback_data="buy_1")
    kb.button(text=f"💳 Софт на Матрешку РП AIM ({PRICE_2}₽)", callback_data="buy_2")
    kb.adjust(1)

    await message.answer(
        "👋 <b>Добро пожаловать!</b>\n\nВыберите товар:",
        reply_markup=kb.as_markup(),
        parse_mode="HTML"
    )

async def create_invoice(callback: types.CallbackQuery, price: int, product_id: int):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass

    try:
        rates = await crypto.get_exchange_rates()
        try:
            usdt_rub_rate = next(x.rate for x in rates if x.source == 'USDT' and x.target == 'RUB')
        except StopIteration:
            usdt_rub_rate = 100.0

        amount_usdt = round(price / usdt_rub_rate, 2)
        if amount_usdt < 0.01:
            amount_usdt = 0.01

        invoice = await crypto.create_invoice(asset='USDT', amount=amount_usdt)

        kb = InlineKeyboardBuilder()
        kb.button(text=f"🔗 Оплатить {amount_usdt} USDT", url=invoice.bot_invoice_url)
        kb.button(text="🔄 Проверить оплату", callback_data=f"check_{invoice.invoice_id}_{product_id}")
        kb.adjust(1)

        await callback.message.edit_text(
            f"💳 <b>Счёт создан</b>\n\nЦена: <code>{price}</code> ₽\nК оплате: <code>{amount_usdt}</code> USDT",
            reply_markup=kb.as_markup(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Ошибка при создании счёта: {e}", exc_info=True)
        await callback.message.answer("❌ Ошибка при создании счёта. Попробуйте позже.")

@dp.callback_query(F.data == "buy_1")
async def buy_1(callback: types.CallbackQuery):
    await create_invoice(callback, PRICE_1, 1)

@dp.callback_query(F.data == "buy_2")
async def buy_2(callback: types.CallbackQuery):
    await create_invoice(callback, PRICE_2, 2)

@dp.callback_query(F.data.startswith("check_"))
async def check_invoice(callback: types.CallbackQuery):
    try:
        _, invoice_id, product_id = callback.data.split("_")
        invoice_id = int(invoice_id)
        product_id = int(product_id)

        invoices = await crypto.get_invoices(invoice_ids=invoice_id)
        if not invoices:
            await callback.answer("❌ Счёт не найден в системе.", show_alert=True)
            return
            
        invoice = invoices[0] if isinstance(invoices, list) else invoices

        # Чтобы протестировать выдачу товара сейчас, можешь заменить "paid" на "active"
        if invoice.status == "paid":
            # Сначала убираем кнопки, чтобы не кликали больше
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except:
                pass

            if product_id == 1:
                instruction = (
                    "✅ <b>Оплата прошла успешно!</b>\n\n"
                    "📦 <b>Ваше приложение готово к скачиванию.</b>\n\n"
                    "📖 <b>Инструкция по установке:</b>\n"
                    "1. Скачайте файл ниже.\n"
                    "2. Откройте его на Android.\n"
                    "3. Разрешите установку...\n"
                    "4. Установите виртуалку.\n"
                    "5. Запустите, добавьте Матрешку.\n"
                    "6. Наслаждайтесь! 🎮\n"
                    "7. Вопросы: @vkhinata или @Faree_1"
                )
                if not os.path.exists(REQUIRED_FILE):
                    await callback.message.answer("❌ Ошибка: файл недоступен. @vkhinata")
                    return
                
                file = FSInputFile(REQUIRED_FILE)
                await callback.message.answer("🎉 Спасибо за покупку!")
                await callback.message.answer(instruction, parse_mode="HTML")
                await callback.message.answer_document(file)
                
            else:  
                instruction = (
                    "✅ <b>Оплата прошла успешно!</b>\n\n"
                    "📦 <b>Ваше приложение готово к скачиванию</b>\n\n"
                    "🔗 Скачать APK:\n"
                    "https://drive.google.com/file/d/1zEdbuSJOZNxFVmDt2P9vksC9MH8aDBCx/view?usp=sharing\n\n"
                    "🎮 <b>Приятной игры!</b>\n\n"
                    "Поддержка: @vkhinata или @Faree_1"
                )
                await callback.message.answer("🎉 Спасибо за покупку!")
                await callback.message.answer(instruction, parse_mode="HTML")
            
        elif invoice.status == "active":
            # ИСПРАВЛЕНИЕ: Используем show_alert вместо answer_message
            await callback.answer(
               "⏳ Оплата ещё не поступила.\nПроверьте транзакцию и попробуйте снова через 1-2 минуты.",
               show_alert=True
            )
        else:
            await callback.answer(f"Статус счёта: {invoice.status}", show_alert=True)
            
    except Exception as e:
        logger.error(f"Ошибка в проверке оплаты: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка. Свяжитесь с поддержкой.", show_alert=True)

@dp.shutdown()
async def on_shutdown():
    await crypto.close()

async def main():
    logger.info("Запуск бота...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
