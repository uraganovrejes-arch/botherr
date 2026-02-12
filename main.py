import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile
from aiocryptopay import AioCryptoPay, Networks 

# Настройка логов
logging.basicConfig(level=logging.INFO)

# --- КОНФИГУРАЦИЯ ---
TG_TOKEN = '8577670166:AAG4qvZhscztfvRuZGdLoqhrhNI2WzE61AQ'
CRYPTO_TOKEN = '528258:AAVh6KxgRDh9Ztw0EsRBC3tzN5E6cz5mMEM'
TARGET_RUB_PRICE = 200  # Цена в рублях

bot = Bot(token=TG_TOKEN)
dp = Dispatcher()

# Работаем в основной сети (Mainnet)
crypto = AioCryptoPay(token=CRYPTO_TOKEN, network=Networks.MAIN_NET)

# --- ЛОГИКА ---

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text=f"💳 Купить доступ ({TARGET_RUB_PRICE}₽)", callback_data="buy_access")
    await message.answer(
        "👋 **Добро пожаловать!**\n\n"
        f"Для получения доступа к обходу ЧСП необходимо оплатить **{TARGET_RUB_PRICE} рублей** в эквиваленте USDT через Crypto Pay.", 
        reply_markup=kb.as_markup(),
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "buy_access")
async def create_invoice(callback: types.CallbackQuery):
    try:
        # 1. Получаем актуальный курс
        rates = await crypto.get_exchange_rates()
        
        # Ищем курс USDT к RUB
        try:
            usdt_rub_rate = next(x.rate for x in rates if x.source == 'USDT' and x.target == 'RUB')
        except StopIteration:
            usdt_rub_rate = 100.0  # Запасной курс, если API не отдало данные
            logging.warning("Курс не найден в API, используем стандартный 100.0")

        # 2. Рассчитываем сумму в USDT
        amount_usdt = round(TARGET_RUB_PRICE / usdt_rub_rate, 2)
        
        # Минималка в CryptoBot обычно 0.01, но на всякий случай:
        if amount_usdt < 0.01:
            amount_usdt = 0.01

        # 3. Создаем счет
        invoice = await crypto.create_invoice(asset='USDT', amount=amount_usdt)
        
        kb = InlineKeyboardBuilder()
        kb.button(text=f"🔗 Оплатить {amount_usdt} USDT", url=invoice.bot_invoice_url)
        kb.button(text="🔄 Проверить оплату", callback_data=f"check_{invoice.invoice_id}")
        kb.adjust(1)
        
        await callback.message.edit_text(
            f"✅ **Счёт создан по текущему курсу!**\n\n"
            f"Цена: `{TARGET_RUB_PRICE}` рублей\n"
            f"К оплате: `{amount_usdt}` USDT\n\n"
            "После оплаты нажмите кнопку ниже для проверки:",
            reply_markup=kb.as_markup(),
            parse_mode="Markdown"
        )
    except Exception as e:
        logging.error(f"Ошибка при создании счета: {e}")
        await callback.message.answer(f"⚠️ Ошибка создания счёта: {str(e)}")
        await callback.answer()

@dp.callback_query(F.data.startswith("check_"))
async def check_invoice(callback: types.CallbackQuery):
    invoice_id = int(callback.data.split("_")[1])
    
    # Получаем данные о счете
    invoices = await crypto.get_invoices(invoice_ids=invoice_id)
    
    if invoices:
        invoice = invoices[0] if isinstance(invoices, list) else invoices
        
        if  invoice.status == 'paid':
            instruction = (
                "✅ **Оплата прошла успешно!**\n\n"
                "📦 **Ваше приложение готово к скачиванию.**\n\n"
                "📖 **Инструкция по установке:**\n"
                "1. Скачайте файл ниже.\n"
                "2. Откройте его на Android.\n"
                "3. Разрешите установку из неизвестных источников, если потребуется.\n"
                "4. Установите виртуалку.\n"
                "5. Запустите, дайте все разрешения, добавьте Матрешку.\n"
                "6. После запускаете Матрешку, скачиваете файлы игры и наслаждайтесь! 🎮\n"
                "7. Если возникнут вопросы, обращайтесь в лс @vkhinata или @Faree\_1 \n"
            )
            
            try:
                # Убедись, что название файла в папке ТОЧНО такое же
                apk_file = FSInputFile("luluboxsuper-2.1.1-(support-GameGuardian).apk") 
                
                await callback.message.edit_text("🎉 Спасибо за покупку!")
                await callback.message.answer(instruction, parse_mode="Markdown")
                await callback.message.answer_document(apk_file, caption="Установочный файл APK")
            except Exception as e:
                logging.error(f"Ошибка при отправке файла: {e}")
                await callback.message.answer("⚠️ Ошибка: Файл не найден на сервере. Обратитесь в поддержку.")
                
        elif invoice.status == 'active':
            await callback.answer("❌ Оплата еще не найдена. Попробуйте через минуту.", show_alert=True)
        else:
            await callback.answer(f"Статус счета: {invoice.status}", show_alert=True)
    else:
        await callback.answer("⚠️ Счёт не найден.", show_alert=True)

async def main():
    print("🚀 Бот запущен (Авто-курс 200₽)...")
    try:
        await dp.start_polling(bot)
    finally:
        await crypto.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")