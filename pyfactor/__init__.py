"""
PyFactor IDE — IDE, написанная только на Python (tkinter + стандартная библиотека).

Запуск:   python pyfactor.py
Ничего устанавливать не нужно.

Что внутри:
  • Файлы + кнопка «Сортировать» (python / libraries / assets / data / other)
  • Редактор с подсветкой; зелёный индикатор = код правильный, красный = ошибка
  • Вкладка Library — каталог библиотек, «＋» вставляет import в код (без pip)
  • Вкладка Bug — быстрый тест / авто (ИИ чинит) / ручной / максимальный
  • Справа: библиотеки в коде, библиотека твоих кодов, ИИ-подсказки, аккаунт
"""
__version__ = "1.0"

try:
  # Register pairing blueprint if Flask is available
  from flask import Flask
  from .pairing import bp as pairing_bp

  def register_pairing(app: Flask):
    app.register_blueprint(pairing_bp)
except Exception:
  # Flask not installed or import failed — ignore in pure editor mode
  pass
