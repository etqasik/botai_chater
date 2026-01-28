import logging
import re
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from transformers import pipeline

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен вашего Telegram бота
BOT_TOKEN = "8488878003:AAEFk0lEBH6LCCvLrkGeO8ZcX12ZaJe1PS8"

# Триггер-фраза для обращения к боту
TRIGGER_PHRASE = "бот"

# Инициализация локальной языковой модели
try:
    generator = pipeline('text-generation', model='sberbank-ai/rugpt3small_based_on_gpt2')
    logger.info("✅ Локальная модель успешно загружена")
except Exception as e:
    logger.error(f"❌ Ошибка загрузки модели: {e}")
    generator = None

async def get_local_response(prompt: str) -> str:
    """Получает ответ от локальной языковой модели"""
    if not generator:
        return "Извините, языковая модель не доступна."
    
    try:
        # Генерируем ответ
        result = generator(
            f"Вопрос: {prompt}\nОтвет:",
            max_length=100,
            num_return_sequences=1,
            temperature=0.7
        )
        
        response = result[0]['generated_text']
        
        # Очищаем ответ от дублирования вопроса
        if "Ответ:" in response:
            response = response.split("Ответ:", 1)[1].strip()
        
        return response[:500]  # Ограничиваем длину ответа
    except Exception as e:
        logger.error(f"Ошибка генерации ответа: {e}")
        return "Извините, произошла ошибка при генерации ответа."

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик всех сообщений в чате"""
    message = update.message
    
    if not message or not message.text:
        return
    
    # Приводим текст к нижнему регистру для регистронезависимого поиска
    message_text = message.text.lower()
    
    # Проверяем, начинается ли сообщение с триггер-фразы
    if message_text.startswith(TRIGGER_PHRASE):
        # Извлекаем запрос после триггер-фразы
        query = message.text[len(TRIGGER_PHRASE):].strip()
        
        # Удаляем возможные знаки препинания после триггер-фразы
        query = re.sub(r'^[^\w\s]', '', query).strip()
        
        if not query:
            return
        
        logger.info(f"Обнаржен запрос к боту от {message.from_user.username}: '{query}'")
        
        # Отправляем индикатор "печатает..."
        await message.chat.send_action(action="typing")
        
        try:
            # Получаем ответ от локальной модели
            response = await get_local_response(query)
            
            # Отправляем ответ в чат
            await message.reply_text(
                text=response,
                reply_to_message_id=message.message_id
            )
            logger.info(f"Отправлен ответ на запрос: '{query}'")
        except Exception as e:
            logger.error(f"Ошибка при отправке ответа: {e}")

def main():
    """Основная функция запуска бота"""
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не указан!")
        return
    
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчик сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Обработчик ошибок
    async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Произошла ошибка: {context.error}")
    
    application.add_error_handler(error_handler)
    
    logger.info("✅ Бот с локальной ИИ моделью запущен и готов к работе!")
    print("🚀 Бот успешно запущен! Обращайтесь к нему с фразой 'Бот ...'")
    
    # Запускаем бота
    application.run_polling()

if __name__ == '__main__':
    main()