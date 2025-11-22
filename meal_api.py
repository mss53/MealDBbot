"""
Модуль для работы с TheMealDB API
"""
import requests
from typing import Optional, List, Dict, Tuple


class MealDBAPI:
    """Класс для взаимодействия с TheMealDB API"""
    
    BASE_URL = "https://www.themealdb.com/api/json/v1/1"
    
    @staticmethod
    def search_meals_by_name(name: str) -> List[Dict]:
        """
        Поиск рецептов по названию
        
        Args:
            name: Название блюда для поиска
            
        Returns:
            Список словарей с информацией о рецептах
        """
        try:
            url = f"{MealDBAPI.BASE_URL}/search.php"
            params = {"s": name}
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("meals") and data["meals"] != "None":
                return data["meals"]
            return []
        except Exception as e:
            print(f"Ошибка при поиске рецептов: {e}")
            return []
    
    @staticmethod
    def get_meal_by_id(meal_id: str) -> Optional[Dict]:
        """
        Получение рецепта по ID
        
        Args:
            meal_id: ID рецепта
            
        Returns:
            Словарь с информацией о рецепте или None
        """
        try:
            url = f"{MealDBAPI.BASE_URL}/lookup.php"
            params = {"i": meal_id}
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("meals") and data["meals"] != "None":
                return data["meals"][0]
            return None
        except Exception as e:
            print(f"Ошибка при получении рецепта: {e}")
            return None
    
    @staticmethod
    def get_random_meal() -> Optional[Dict]:
        """
        Получение случайного рецепта
        
        Returns:
            Словарь с информацией о рецепте или None
        """
        try:
            url = f"{MealDBAPI.BASE_URL}/random.php"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("meals") and data["meals"] != "None":
                return data["meals"][0]
            return None
        except Exception as e:
            print(f"Ошибка при получении случайного рецепта: {e}")
            return None
    
    @staticmethod
    def format_meal_info(meal: Dict) -> Tuple[str, str]:
        """
        Форматирование информации о рецепте для отправки в Telegram
        
        Args:
            meal: Словарь с информацией о рецепте
            
        Returns:
            Кортеж (отформатированный текст, URL изображения)
        """
        if not meal:
            return "Рецепт не найден", ""
        
        name = meal.get("strMeal", "Без названия")
        category = meal.get("strCategory", "Не указана")
        area = meal.get("strArea", "Не указана")
        instructions = meal.get("strInstructions", "Инструкции отсутствуют")
        image_url = meal.get("strMealThumb", "")
        
        # Формируем список ингредиентов
        ingredients = []
        for i in range(1, 21):  # API может содержать до 20 ингредиентов
            ingredient = meal.get(f"strIngredient{i}", "").strip()
            measure = meal.get(f"strMeasure{i}", "").strip()
            if ingredient:
                if measure:
                    ingredients.append(f"• {ingredient} - {measure}")
                else:
                    ingredients.append(f"• {ingredient}")
        
        ingredients_text = "\n".join(ingredients) if ingredients else "Ингредиенты не указаны"
        
        # Обрезаем инструкции, если они слишком длинные
        if len(instructions) > 1000:
            instructions = instructions[:1000] + "..."
        
        text = f"🍽 <b>{name}</b>\n\n"
        text += f"📂 Категория: {category}\n"
        text += f"🌍 Кухня: {area}\n\n"
        text += f"<b>Ингредиенты:</b>\n{ingredients_text}\n\n"
        text += f"<b>Инструкции:</b>\n{instructions}"
        
        # Добавляем ссылку на видеорецепт, если она есть
        video_url = meal.get("strYoutube", "").strip()
        if video_url:
            text += f"\n\n🎥 <b>Видеорецепт:</b>\n<a href=\"{video_url}\">Смотреть видео на YouTube</a>"
        
        return text, image_url

