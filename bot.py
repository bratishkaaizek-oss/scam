import os
import sqlite3
import json
import hashlib
import hmac
from flask import Flask, request, jsonify, render_template_string
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# Конфигурация
BOT_TOKEN = "8277120088:AAHkCL1Bq6PdM8iYeLqbxVRIKr7ADwYVsbY"
APP_URL = "https://yourdomain.com"  # Заменить на реальный URL

app = Flask(__name__)


# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('casino_bot.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY, 
                  username TEXT,
                  first_name TEXT,
                  balance INTEGER DEFAULT 100,
                  created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  amount INTEGER,
                  type TEXT,
                  description TEXT,
                  created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    conn.commit()
    conn.close()


init_db()

# HTML для Mini App
mini_app_html = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🎰 CSGO Cases Casino</title>
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        :root {
            --bg-primary: #0c0c0c;
            --bg-secondary: #1a1a2e;
            --accent-gold: #ffd700;
            --accent-red: #ff4444;
            --accent-green: #00ff00;
            --text-white: #ffffff;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: linear-gradient(135deg, var(--bg-primary), var(--bg-secondary));
            color: var(--text-white);
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 100%;
            margin: 0 auto;
        }

        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(30, 30, 46, 0.8);
            border-radius: 15px;
            backdrop-filter: blur(10px);
        }

        .balance-container {
            background: linear-gradient(145deg, #1e1e2e, #2d2d4e);
            padding: 15px;
            border-radius: 12px;
            margin-bottom: 25px;
            border: 2px solid var(--accent-gold);
            box-shadow: 0 8px 25px rgba(255, 215, 0, 0.2);
        }

        .balance {
            font-size: 28px;
            font-weight: bold;
            color: var(--accent-gold);
            text-shadow: 0 0 15px rgba(255, 215, 0, 0.6);
        }

        .cases-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
            margin-bottom: 30px;
        }

        .case {
            background: linear-gradient(145deg, #252547, #3a3a6e);
            border-radius: 12px;
            padding: 20px;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 2px solid transparent;
            text-align: center;
            position: relative;
            overflow: hidden;
        }

        .case::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: linear-gradient(45deg, transparent, rgba(255, 215, 0, 0.1), transparent);
            transform: rotate(45deg);
            transition: all 0.5s ease;
        }

        .case:hover::before {
            animation: shine 1.5s infinite;
        }

        .case:hover {
            transform: translateY(-5px) scale(1.05);
            border-color: var(--accent-gold);
            box-shadow: 0 15px 35px rgba(255, 215, 0, 0.3);
        }

        .case h3 {
            font-size: 16px;
            margin-bottom: 10px;
            color: var(--text-white);
        }

        .case-price {
            color: var(--accent-gold);
            font-size: 18px;
            font-weight: bold;
        }

        .result-container {
            background: rgba(30, 30, 46, 0.9);
            padding: 20px;
            border-radius: 15px;
            margin-top: 20px;
            min-height: 80px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px solid transparent;
            transition: all 0.3s ease;
        }

        .win {
            color: var(--accent-green);
            border-color: var(--accent-green);
            text-shadow: 0 0 20px rgba(0, 255, 0, 0.7);
        }

        .lose {
            color: var(--accent-red);
            border-color: var(--accent-red);
            text-shadow: 0 0 20px rgba(255, 68, 68, 0.7);
        }

        .result-text {
            font-size: 22px;
            font-weight: bold;
            text-align: center;
        }

        .animation {
            animation: resultPulse 0.8s ease-in-out;
        }

        @keyframes shine {
            0% { transform: rotate(45deg) translateX(-100%); }
            100% { transform: rotate(45deg) translateX(100%); }
        }

        @keyframes resultPulse {
            0% { transform: scale(0.8); opacity: 0; }
            50% { transform: scale(1.1); opacity: 1; }
            100% { transform: scale(1); opacity: 1; }
        }

        .tg-button {
            background: linear-gradient(145deg, #2481cc, #2a96ff);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 10px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.3s ease;
            margin-top: 20px;
            width: 100%;
        }

        .tg-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(42, 150, 255, 0.4);
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎰 CSGO CASES</h1>
            <p>Попробуй удачу! Открывай кейсы и выигрывай звёзды!</p>
        </div>

        <div class="balance-container">
            <div class="balance">⭐ <span id="userBalance">100</span></div>
        </div>

        <div class="cases-grid">
            <div class="case" onclick="openCase(13)">
                <h3>ОБЫЧНЫЙ</h3>
                <div class="case-price">13 ⭐</div>
            </div>

            <div class="case" onclick="openCase(25)">
                <h3>РЕДКИЙ</h3>
                <div class="case-price">25 ⭐</div>
            </div>

            <div class="case" onclick="openCase(50)">
                <h3>ЭПИЧЕСКИЙ</h3>
                <div class="case-price">50 ⭐</div>
            </div>

            <div class="case" onclick="openCase(100)">
                <h3>ЛЕГЕНДАРНЫЙ</h3>
                <div class="case-price">100 ⭐</div>
            </div>

            <div class="case" onclick="openCase(250)">
                <h3>УЛЬТРА</h3>
                <div class="case-price">250 ⭐</div>
            </div>
        </div>

        <div class="result-container" id="resultContainer">
            <div class="result-text" id="resultText">Выберите кейс для открытия</div>
        </div>

        <button class="tg-button" onclick="Telegram.WebApp.close()">ЗАКРЫТЬ</button>
    </div>

    <script>
        let userBalance = 100;

        // Инициализация Telegram WebApp
        Telegram.WebApp.ready();
        Telegram.WebApp.expand();
        Telegram.WebApp.enableClosingConfirmation();

        function openCase(price) {
            if (userBalance < price) {
                showResult('Недостаточно звёзд!', 'lose');
                return;
            }

            // Показываем анимацию загрузки
            showResult('Открываем...', '');

            // Симуляция "открытия" кейса с задержкой
            setTimeout(() => {
                // ВСЕГДА 0 звёзд - как и требовалось
                const winAmount = 0;

                userBalance = userBalance - price + winAmount;
                document.getElementById('userBalance').textContent = userBalance;

                if (winAmount === 0) {
                    showResult('Вы выиграли: 0 ⭐', 'lose');
                } else {
                    showResult(`ВЫИГРЫШ: ${winAmount} ⭐!`, 'win');
                }

                // Сохраняем в базу через бекенд
                updateUserBalance(winAmount, price);

            }, 2000);
        }

        function showResult(text, type) {
            const container = document.getElementById('resultContainer');
            const textElement = document.getElementById('resultText');

            container.className = 'result-container';
            if (type) {
                container.classList.add(type);
            }

            textElement.textContent = text;
            container.classList.add('animation');

            setTimeout(() => {
                container.classList.remove('animation');
            }, 800);
        }

        function updateUserBalance(win, price) {
            // Здесь будет вызов к бекенду для обновления баланса
            console.log(`Обновление баланса: выигрыш ${win}, цена ${price}`);
        }
    </script>
</body>
</html>
"""


# Flask роуты для Mini App
@app.route('/mini-app')
def mini_app():
    return render_template_string(mini_app_html)


@app.route('/api/update-balance', methods=['POST'])
def api_update_balance():
    data = request.json
    # Здесь будет логика обновления баланса в БД
    return jsonify({'success': True, 'new_balance': 100})


# Telegram Bot Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🎰 Открыть Mini App", web_app={'url': APP_URL + '/mini-app'})]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "Добро пожаловать в CSGO Cases Casino! 🎰\n\n"
        "Нажмите кнопку ниже чтобы открыть кейсы и испытать удачу!",
        reply_markup=reply_markup
    )


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    # Получаем баланс из БД
    balance = 100  # Заглушка
    await update.message.reply_text(f"💰 Ваш баланс: {balance} ⭐")


# Основная функция запуска
def main():
    # Инициализация бота
    application = Application.builder().token(BOT_TOKEN).build()

    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("balance", balance))

    # Запускаем бот
    application.run_polling()

    # Запускаем Flask сервер для Mini App
    if __name__ == '__main__':
        app.run(host='0.0.0.0', port=5000, debug=True)


# Инструкция по настройке:
"""
1. Установите зависимости:
pip install python-telegram-bot flask

2. Замените BOT_TOKEN на реальный токен вашего бота
3. Замените APP_URL на ваш домен
4. Настройте вебхук или используйте polling
5. Для продакшена используйте nginx + gunicorn
"""


# Альтернатива: если нужно только WebApp без бота
@app.route('/webapp')
def webapp_only():
    """Страница для прямого доступа к WebApp"""
    return render_template_string(mini_app_html)


if __name__ == '__main__':
    # Запуск Flask сервера для WebApp
    app.run(host='0.0.0.0', port=5000, debug=True)