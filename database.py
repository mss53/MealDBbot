"""
Модуль для работы с базой данных избранных рецептов
"""
import sqlite3
import json
from typing import List, Dict, Optional


class Database:
    """Класс для работы с базой данных SQLite"""
    
    def __init__(self, db_name: str = "favorites.db"):
        """
        Инициализация базы данных
        
        Args:
            db_name: Имя файла базы данных
        """
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        """Получение соединения с базой данных"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Инициализация таблицы избранных рецептов"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                meal_id TEXT NOT NULL,
                meal_data TEXT NOT NULL,
                rating INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, meal_id)
            )
        """)
        
        # Добавляем колонку rating, если её еще нет (для существующих баз данных)
        try:
            cursor.execute("ALTER TABLE favorites ADD COLUMN rating INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            # Колонка уже существует
            pass
        
        # Создаем отдельную таблицу для рейтингов (независимо от избранного)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                meal_id TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, meal_id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_favorite(self, user_id: int, meal_id: str, meal_data: Dict) -> bool:
        """
        Добавление рецепта в избранное
        
        Args:
            user_id: ID пользователя Telegram
            meal_id: ID рецепта
            meal_data: Данные рецепта в виде словаря
            
        Returns:
            True если успешно добавлено, False если уже существует
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            meal_json = json.dumps(meal_data)
            cursor.execute("""
                INSERT OR IGNORE INTO favorites (user_id, meal_id, meal_data)
                VALUES (?, ?, ?)
            """, (user_id, meal_id, meal_json))
            
            conn.commit()
            success = cursor.rowcount > 0
            conn.close()
            return success
        except Exception as e:
            print(f"Ошибка при добавлении в избранное: {e}")
            conn.close()
            return False
    
    def remove_favorite(self, user_id: int, meal_id: str) -> bool:
        """
        Удаление рецепта из избранного
        
        Args:
            user_id: ID пользователя Telegram
            meal_id: ID рецепта
            
        Returns:
            True если успешно удалено, False если не найдено
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                DELETE FROM favorites
                WHERE user_id = ? AND meal_id = ?
            """, (user_id, meal_id))
            
            conn.commit()
            success = cursor.rowcount > 0
            conn.close()
            return success
        except Exception as e:
            print(f"Ошибка при удалении из избранного: {e}")
            conn.close()
            return False
    
    def is_favorite(self, user_id: int, meal_id: str) -> bool:
        """
        Проверка, находится ли рецепт в избранном
        
        Args:
            user_id: ID пользователя Telegram
            meal_id: ID рецепта
            
        Returns:
            True если рецепт в избранном, False иначе
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT COUNT(*) as count FROM favorites
                WHERE user_id = ? AND meal_id = ?
            """, (user_id, meal_id))
            
            result = cursor.fetchone()
            conn.close()
            return result["count"] > 0
        except Exception as e:
            print(f"Ошибка при проверке избранного: {e}")
            conn.close()
            return False
    
    def set_rating(self, user_id: int, meal_id: str, rating: int) -> bool:
        """
        Установка рейтинга для рецепта (независимо от избранного)
        
        Args:
            user_id: ID пользователя Telegram
            meal_id: ID рецепта
            rating: Рейтинг от 0 до 5 (0 = удаление рейтинга)
            
        Returns:
            True если успешно, False иначе
        """
        if rating < 0 or rating > 5:
            return False
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if rating == 0:
                # Удаление рейтинга
                cursor.execute("""
                    DELETE FROM ratings
                    WHERE user_id = ? AND meal_id = ?
                """, (user_id, meal_id))
            else:
                # Установка или обновление рейтинга
                cursor.execute("""
                    INSERT INTO ratings (user_id, meal_id, rating, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(user_id, meal_id) DO UPDATE SET
                        rating = ?,
                        updated_at = CURRENT_TIMESTAMP
                """, (user_id, meal_id, rating, rating))
            
            # Также обновляем рейтинг в таблице favorites, если рецепт там есть
            cursor.execute("""
                UPDATE favorites
                SET rating = ?
                WHERE user_id = ? AND meal_id = ?
            """, (rating, user_id, meal_id))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка при установке рейтинга: {e}")
            conn.close()
            return False
    
    def get_rating(self, user_id: int, meal_id: str) -> int:
        """
        Получение рейтинга рецепта (независимо от избранного)
        
        Args:
            user_id: ID пользователя Telegram
            meal_id: ID рецепта
            
        Returns:
            Рейтинг от 0 до 5 (0 если не установлен)
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Сначала проверяем в таблице ratings
            cursor.execute("""
                SELECT rating FROM ratings
                WHERE user_id = ? AND meal_id = ?
            """, (user_id, meal_id))
            
            row = cursor.fetchone()
            if row:
                conn.close()
                return row["rating"] or 0
            
            # Если нет в ratings, проверяем в favorites (для обратной совместимости)
            cursor.execute("""
                SELECT rating FROM favorites
                WHERE user_id = ? AND meal_id = ?
            """, (user_id, meal_id))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return row["rating"] or 0
            return 0
        except Exception as e:
            print(f"Ошибка при получении рейтинга: {e}")
            conn.close()
            return 0
    
    def get_favorites(self, user_id: int) -> List[Dict]:
        """
        Получение всех избранных рецептов пользователя, отсортированных по рейтингу
        
        Args:
            user_id: ID пользователя Telegram
            
        Returns:
            Список словарей с данными рецептов (отсортированных по убыванию рейтинга)
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Получаем избранные рецепты с рейтингами из таблицы ratings
            cursor.execute("""
                SELECT f.meal_data, COALESCE(r.rating, f.rating, 0) as rating
                FROM favorites f
                LEFT JOIN ratings r ON f.user_id = r.user_id AND f.meal_id = r.meal_id
                WHERE f.user_id = ?
                ORDER BY COALESCE(r.rating, f.rating, 0) DESC, f.created_at DESC
            """, (user_id,))
            
            rows = cursor.fetchall()
            favorites = []
            for row in rows:
                meal_data = json.loads(row["meal_data"])
                # Добавляем рейтинг в данные рецепта для удобства
                meal_data["_rating"] = row["rating"] or 0
                favorites.append(meal_data)
            
            conn.close()
            return favorites
        except Exception as e:
            print(f"Ошибка при получении избранного: {e}")
            conn.close()
            return []

