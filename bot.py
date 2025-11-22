"""
Основной файл Telegram-бота для поиска рецептов
"""
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from dotenv import load_dotenv
from meal_api import MealDBAPI
from database import Database

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация базы данных
db = Database()

# Состояния для обработки сообщений
WAITING_FOR_SEARCH = "waiting_for_search"


def get_main_menu_keyboard():
    """Создание клавиатуры главного меню"""
    keyboard = [
        [
            InlineKeyboardButton("🔍 Поиск рецептов", callback_data="search_recipes"),
            InlineKeyboardButton("⭐ Мои рецепты", callback_data="my_recipes")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_recipe_keyboard(meal_id: str, user_id: int, is_favorite: bool = False, current_rating: int = 0):
    """
    Создание клавиатуры для рецепта
    
    Args:
        meal_id: ID рецепта
        user_id: ID пользователя
        is_favorite: Находится ли рецепт в избранном
        current_rating: Текущий рейтинг рецепта (0-5)
    """
    favorite_text = "❌ Удалить из избранного" if is_favorite else "⭐ Добавить в избранное"
    keyboard = []
    
    # Кнопки избранного и поиска
    keyboard.append([
        InlineKeyboardButton(favorite_text, callback_data=f"favorite_{meal_id}"),
        InlineKeyboardButton("🔍 Новый поиск", callback_data="search_recipes")
    ])
    
    # Кнопки рейтинга (доступны для всех рецептов)
    rating_text = f"⭐ Рейтинг: {current_rating}/5" if current_rating > 0 else "⭐ Оценить рецепт"
    keyboard.append([
        InlineKeyboardButton(rating_text, callback_data=f"rate_menu_{meal_id}")
    ])
    
    # Кнопки для быстрой оценки (1-5 звезд) - показываем если есть текущий рейтинг
    if current_rating > 0:
        stars = "⭐" * current_rating + "☆" * (5 - current_rating)
        keyboard.append([
            InlineKeyboardButton(stars, callback_data=f"rate_menu_{meal_id}")
        ])
    
    # Главное меню
    keyboard.append([
        InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_rating_keyboard(meal_id: str, current_rating: int = 0):
    """
    Создание клавиатуры для выбора рейтинга
    
    Args:
        meal_id: ID рецепта
        current_rating: Текущий рейтинг (0-5)
    """
    keyboard = []
    
    # Кнопки рейтинга (1-5 звезд)
    rating_buttons = []
    for i in range(1, 6):
        star_icon = "⭐" if i <= current_rating else "☆"
        rating_buttons.append(
            InlineKeyboardButton(f"{star_icon} {i}", callback_data=f"rate_{meal_id}_{i}")
        )
    keyboard.append(rating_buttons)
    
    # Кнопка удаления рейтинга (если есть)
    if current_rating > 0:
        keyboard.append([
            InlineKeyboardButton("❌ Удалить оценку", callback_data=f"rate_{meal_id}_0")
        ])
    
    # Кнопка назад
    keyboard.append([
        InlineKeyboardButton("◀️ Назад к рецепту", callback_data=f"meal_{meal_id}")
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_search_results_keyboard(meals):
    """
    Создание клавиатуры для результатов поиска
    
    Args:
        meals: Список найденных рецептов
    """
    keyboard = []
    
    # Добавляем кнопки для каждого рецепта (максимум 10)
    for meal in meals[:10]:
        meal_name = meal.get("strMeal", "Без названия")
        meal_id = meal.get("idMeal", "")
        # Обрезаем длинные названия для кнопки
        button_text = meal_name[:40] + "..." if len(meal_name) > 40 else meal_name
        keyboard.append([
            InlineKeyboardButton(f"🍽 {button_text}", callback_data=f"meal_{meal_id}")
        ])
    
    # Добавляем навигационные кнопки
    keyboard.append([
        InlineKeyboardButton("🔍 Новый поиск", callback_data="search_recipes"),
        InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_favorites_keyboard(favorites=None):
    """
    Создание клавиатуры для списка избранного
    
    Args:
        favorites: Список избранных рецептов (опционально)
    """
    keyboard = []
    
    # Добавляем кнопки для каждого рецепта (максимум 10)
    if favorites:
        for meal in favorites[:10]:
            meal_name = meal.get("strMeal", "Без названия")
            meal_id = meal.get("idMeal", "")
            rating = meal.get("_rating", 0)
            # Обрезаем длинные названия для кнопки
            button_text = meal_name[:35] + "..." if len(meal_name) > 35 else meal_name
            # Добавляем рейтинг к названию, если он есть
            if rating > 0:
                stars = "⭐" * rating
                button_text = f"{stars} {button_text}"
            else:
                button_text = f"🍽 {button_text}"
            keyboard.append([
                InlineKeyboardButton(button_text, callback_data=f"meal_{meal_id}")
            ])
    
    # Добавляем навигационные кнопки
    keyboard.append([
        InlineKeyboardButton("🔍 Поиск рецептов", callback_data="search_recipes"),
        InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
    ])
    
    return InlineKeyboardMarkup(keyboard)


async def edit_or_send_message(query, text: str, reply_markup=None, parse_mode=None):
    """
    Универсальная функция для редактирования сообщения или отправки нового
    
    Args:
        query: CallbackQuery объект
        text: Текст сообщения
        reply_markup: Клавиатура (опционально)
        parse_mode: Режим парсинга (опционально)
    """
    try:
        # Пытаемся отредактировать сообщение
        if query.message.photo:
            # Если сообщение содержит фото, редактируем подпись
            await query.edit_message_caption(
                caption=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        else:
            # Если сообщение содержит только текст, редактируем текст
            await query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
    except Exception as e:
        # Если редактирование не удалось, отправляем новое сообщение
        logger.warning(f"Не удалось отредактировать сообщение: {e}")
        await query.message.reply_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    welcome_text = (
        f"Привет, {user.first_name}! 👋\n\n"
        "Я бот для поиска рецептов блюд! 🍽\n\n"
        "Выберите действие:"
    )
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_menu_keyboard()
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data
    
    if data == "main_menu":
        await edit_or_send_message(
            query,
            "Выберите действие:",
            reply_markup=get_main_menu_keyboard()
        )
    
    elif data == "search_recipes":
        context.user_data["state"] = WAITING_FOR_SEARCH
        await edit_or_send_message(
            query,
            "🔍 Введите название блюда для поиска:",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
            ]])
        )
    
    elif data == "my_recipes":
        favorites = db.get_favorites(user_id)
        
        if not favorites:
            await edit_or_send_message(
                query,
                "⭐ У вас пока нет избранных рецептов.\n\n"
                "Добавьте рецепты в избранное, чтобы они появились здесь!",
                reply_markup=get_favorites_keyboard()
            )
        else:
            text = f"⭐ <b>Ваши избранные рецепты</b> ({len(favorites)})\n\n"
            text += "Нажмите на рецепт, чтобы просмотреть его:\n\n"
            text += "<i>Рецепты отсортированы по рейтингу (5⭐ сверху)</i>"
            
            if len(favorites) > 10:
                text += f"\n\n<i>Показано первых 10 из {len(favorites)} рецептов</i>"
            
            await edit_or_send_message(
                query,
                text,
                reply_markup=get_favorites_keyboard(favorites),
                parse_mode="HTML"
            )
    
    elif data.startswith("favorite_"):
        meal_id = data.replace("favorite_", "")
        meal = MealDBAPI.get_meal_by_id(meal_id)
        
        if not meal:
            await query.answer("Рецепт не найден", show_alert=True)
            return
        
        is_favorite = db.is_favorite(user_id, meal_id)
        
        if is_favorite:
            # Удаляем из избранного
            success = db.remove_favorite(user_id, meal_id)
            if success:
                await query.answer("Рецепт удален из избранного ❌")
                is_favorite = False
            else:
                await query.answer("Ошибка при удалении", show_alert=True)
        else:
            # Добавляем в избранное
            success = db.add_favorite(user_id, meal_id, meal)
            if success:
                await query.answer("Рецепт добавлен в избранное ⭐")
                is_favorite = True
            else:
                await query.answer("Рецепт уже в избранном", show_alert=True)
                is_favorite = True
        
        # Обновляем кнопку
        text, image_url = MealDBAPI.format_meal_info(meal)
        current_rating = db.get_rating(user_id, meal_id)
        keyboard = get_recipe_keyboard(meal_id, user_id, is_favorite, current_rating)
        
        # Обновляем сообщение с учетом того, что оно может содержать фото
        if query.message.photo:
            # Если сообщение содержит фото, обновляем только подпись и клавиатуру
            try:
                await query.edit_message_caption(
                    caption=text,
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
            except Exception as e:
                logger.warning(f"Не удалось обновить подпись: {e}")
                # Если не удалось, отправляем новое сообщение
                if image_url:
                    await query.message.reply_photo(
                        photo=image_url,
                        caption=text,
                        parse_mode="HTML",
                        reply_markup=keyboard
                    )
                else:
                    await query.message.reply_text(
                        text,
                        parse_mode="HTML",
                        reply_markup=keyboard
                    )
        else:
            # Если сообщение содержит только текст, обновляем текст
            await edit_or_send_message(
                query,
                text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
    
    elif data.startswith("meal_"):
        meal_id = data.replace("meal_", "")
        meal = MealDBAPI.get_meal_by_id(meal_id)
        
        if not meal:
            await query.answer("Рецепт не найден", show_alert=True)
            return
        
        is_favorite = db.is_favorite(user_id, meal_id)
        text, image_url = MealDBAPI.format_meal_info(meal)
        current_rating = db.get_rating(user_id, meal_id)
        keyboard = get_recipe_keyboard(meal_id, user_id, is_favorite, current_rating)
        
        if image_url:
            await query.message.reply_photo(
                photo=image_url,
                caption=text,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await query.message.reply_text(
                text,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        
        await query.answer()
    
    elif data.startswith("rate_menu_"):
        # Показываем меню выбора рейтинга
        meal_id = data.replace("rate_menu_", "")
        current_rating = db.get_rating(user_id, meal_id)
        
        rating_text = (
            f"⭐ <b>Оцените рецепт</b>\n\n"
            f"Текущая оценка: {'⭐' * current_rating + '☆' * (5 - current_rating) if current_rating > 0 else 'Не оценено'}\n\n"
            "Выберите оценку от 1 до 5 звезд:"
        )
        
        keyboard = get_rating_keyboard(meal_id, current_rating)
        
        await edit_or_send_message(
            query,
            rating_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    elif data.startswith("rate_"):
        # Обработка установки рейтинга
        parts = data.split("_")
        if len(parts) >= 3:
            meal_id = parts[1]
            rating = int(parts[2])
            
            if rating == 0:
                # Удаление рейтинга
                db.set_rating(user_id, meal_id, 0)
                await query.answer("Оценка удалена")
            else:
                # Установка рейтинга
                success = db.set_rating(user_id, meal_id, rating)
                if success:
                    await query.answer(f"Оценка {rating} ⭐ установлена!")
                else:
                    await query.answer("Ошибка при установке оценки", show_alert=True)
                    return
            
            # Возвращаемся к рецепту через редактирование текущего сообщения
            meal = MealDBAPI.get_meal_by_id(meal_id)
            if meal:
                is_favorite = db.is_favorite(user_id, meal_id)
                current_rating = db.get_rating(user_id, meal_id)
                text, image_url = MealDBAPI.format_meal_info(meal)
                keyboard = get_recipe_keyboard(meal_id, user_id, is_favorite, current_rating)
                
                # Редактируем текущее сообщение
                await edit_or_send_message(
                    query,
                    text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_id = update.effective_user.id
    text = update.message.text.strip()
    
    # Проверяем, ожидаем ли мы поисковый запрос
    if context.user_data.get("state") == WAITING_FOR_SEARCH:
        context.user_data["state"] = None
        
        if not text:
            await update.message.reply_text(
                "Пожалуйста, введите название блюда для поиска.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
                ]])
            )
            return
        
        # Поиск рецептов
        await update.message.reply_text("🔍 Ищу рецепты...")
        meals = MealDBAPI.search_meals_by_name(text)
        
        if not meals:
            await update.message.reply_text(
                f"😔 Рецепты по запросу '{text}' не найдены.\n\n"
                "Попробуйте другой запрос:",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔍 Новый поиск", callback_data="search_recipes"),
                    InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
                ]])
            )
            return
        
        # Показываем результаты поиска
        if len(meals) == 1:
            # Если найден один рецепт, показываем его сразу
            meal = meals[0]
            meal_id = meal.get("idMeal", "")
            is_favorite = db.is_favorite(user_id, meal_id)
            meal_text, image_url = MealDBAPI.format_meal_info(meal)
            current_rating = db.get_rating(user_id, meal_id)
            keyboard = get_recipe_keyboard(meal_id, user_id, is_favorite, current_rating)
            
            if image_url:
                await update.message.reply_photo(
                    photo=image_url,
                    caption=meal_text,
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
            else:
                await update.message.reply_text(
                    meal_text,
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
        else:
            # Если найдено несколько рецептов, показываем список с кнопками
            results_text = f"🔍 <b>Найдено рецептов: {len(meals)}</b>\n\n"
            results_text += "Нажмите на рецепт, чтобы просмотреть его:"
            
            if len(meals) > 10:
                results_text += f"\n\n<i>Показано первых 10 из {len(meals)} рецептов</i>"
            
            keyboard = get_search_results_keyboard(meals)
            
            await update.message.reply_text(
                results_text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
    else:
        # Если не ожидаем поисковый запрос, показываем главное меню
        await update.message.reply_text(
            "Выберите действие:",
            reply_markup=get_main_menu_keyboard()
        )


async def meal_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /meal_<id> для просмотра рецепта"""
    user_id = update.effective_user.id
    command = update.message.text
    
    if command and command.startswith("/meal_"):
        meal_id = command.replace("/meal_", "").strip()
        if not meal_id:
            await update.message.reply_text(
                "Неверный формат команды. Используйте: /meal_<id>",
                reply_markup=get_main_menu_keyboard()
            )
            return
            
        meal = MealDBAPI.get_meal_by_id(meal_id)
        
        if not meal:
            await update.message.reply_text(
                "Рецепт не найден",
                reply_markup=get_main_menu_keyboard()
            )
            return
        
        is_favorite = db.is_favorite(user_id, meal_id)
        text, image_url = MealDBAPI.format_meal_info(meal)
        current_rating = db.get_rating(user_id, meal_id)
        keyboard = get_recipe_keyboard(meal_id, user_id, is_favorite, current_rating)
        
        if image_url:
            await update.message.reply_photo(
                photo=image_url,
                caption=text,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await update.message.reply_text(
                text,
                parse_mode="HTML",
                reply_markup=keyboard
            )


def main():
    """Основная функция запуска бота"""
    # Получение токена бота из переменных окружения
    bot_token = os.getenv("BOT_TOKEN")
    
    if not bot_token:
        logger.error("BOT_TOKEN не найден в переменных окружения!")
        print("ОШИБКА: Установите BOT_TOKEN в файле .env")
        return
    
    # Создание приложения
    application = Application.builder().token(bot_token).build()
    
    # Регистрация обработчиков (порядок важен!)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    # Обработчик для команд вида /meal_<id> (обрабатывает все команды, кроме /start)
    application.add_handler(MessageHandler(
        filters.COMMAND & ~filters.Regex(r"^/start$"),
        meal_command
    ))
    # Обработчик для текстовых сообщений (должен быть последним)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Запуск бота
    logger.info("Бот запущен...")
    print("Бот запущен и готов к работе!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

