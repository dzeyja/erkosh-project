#!/bin/bash

# Скрипт для запуска Flask приложения

# Переход в директорию проекта
cd "$(dirname "$0")"

# Установка PYTHONPATH для использования библиотек из venv
export PYTHONPATH="$(pwd)/venv/lib/python3.13/site-packages:$PYTHONPATH"

# Запуск приложения через системный python3
/usr/bin/python3 app.py

