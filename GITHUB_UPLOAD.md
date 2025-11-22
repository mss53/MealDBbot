# Инструкция по загрузке проекта на GitHub

## Вариант 1: Через GitHub Desktop (рекомендуется для начинающих)

1. **Скачайте и установите GitHub Desktop:**
   - Перейдите на https://desktop.github.com/
   - Скачайте и установите приложение

2. **Создайте репозиторий на GitHub:**
   - Зайдите на https://github.com
   - Нажмите кнопку "+" в правом верхнем углу
   - Выберите "New repository"
   - Назовите репозиторий (например: `MealDBbot`)
   - Выберите "Public" или "Private"
   - НЕ добавляйте README, .gitignore или лицензию (они уже есть)
   - Нажмите "Create repository"

3. **Откройте проект в GitHub Desktop:**
   - Откройте GitHub Desktop
   - File → Add Local Repository
   - Выберите папку `D:\MealDBbot`
   - Нажмите "Publish repository"
   - Выберите созданный репозиторий
   - Нажмите "Publish repository"

## Вариант 2: Через командную строку (если Git установлен)

1. **Установите Git (если еще не установлен):**
   - Скачайте с https://git-scm.com/download/win
   - Установите с настройками по умолчанию

2. **Откройте PowerShell или Command Prompt в папке проекта:**
   ```powershell
   cd D:\MealDBbot
   ```

3. **Инициализируйте Git репозиторий:**
   ```powershell
   git init
   ```

4. **Добавьте все файлы:**
   ```powershell
   git add .
   ```

5. **Создайте первый коммит:**
   ```powershell
   git commit -m "Initial commit: Telegram bot for recipe search with favorites and ratings"
   ```

6. **Создайте репозиторий на GitHub:**
   - Зайдите на https://github.com
   - Нажмите "+" → "New repository"
   - Назовите репозиторий (например: `MealDBbot`)
   - НЕ добавляйте README, .gitignore или лицензию
   - Нажмите "Create repository"

7. **Подключите удаленный репозиторий и загрузите:**
   ```powershell
   git branch -M main
   git remote add origin https://github.com/ВАШ_USERNAME/MealDBbot.git
   git push -u origin main
   ```
   
   Замените `ВАШ_USERNAME` на ваш GitHub username.

## Важно!

⚠️ **Перед загрузкой убедитесь, что:**
- Файл `.env` с токеном бота НЕ будет загружен (он уже в .gitignore)
- Файл `favorites.db` НЕ будет загружен (он уже в .gitignore)
- Все чувствительные данные защищены

## Что будет загружено:

✅ `bot.py` - основной файл бота
✅ `meal_api.py` - модуль для работы с API
✅ `database.py` - модуль базы данных
✅ `requirements.txt` - зависимости
✅ `README.md` - документация
✅ `.gitignore` - файлы для игнорирования

## После загрузки:

1. Обновите README.md, если нужно добавить ссылку на репозиторий
2. Добавьте описание проекта на странице репозитория
3. При необходимости добавьте теги (tags) для версий

