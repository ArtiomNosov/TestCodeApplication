FROM python:3.11-slim

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

# Создание пользователя для безопасного выполнения
RUN useradd --create-home --shell /bin/bash --uid 1000 appuser \
    && mkdir -p /app /tmp/code_execution \
    && chown -R appuser:appuser /app /tmp/code_execution

# Установка Python зависимостей
COPY requirements.txt /app/
WORKDIR /app
RUN pip install --no-cache-dir -r requirements.txt

# Копирование исходного кода
COPY . /app/
RUN chown -R appuser:appuser /app

# Создаем скрипт запуска для настройки прав
RUN echo '#!/bin/bash\n\
chmod 777 /tmp/code_execution /tmp/venvs\n\
exec gosu appuser uvicorn main:app --host 0.0.0.0 --port 8000' > /app/start.sh \
    && chmod +x /app/start.sh

# Устанавливаем gosu для безопасного переключения пользователей
RUN apt-get update && apt-get install -y gosu && rm -rf /var/lib/apt/lists/*

# Переменные окружения по умолчанию
ENV MAX_WORKERS=4
ENV DEFAULT_TIMEOUT=10
ENV DEFAULT_LANG_VERSION=3.11
ENV DEFAULT_ENVIRONMENT=default
ENV MAX_CPU_PERCENT=50
ENV MAX_MEMORY_MB=512
ENV MAX_EXECUTION_TIME=30
ENV ENABLE_NETWORK=false
ENV REQUIREMENTS_DIR=/app/requirements
ENV TEMP_DIR=/tmp/code_execution

# Открытие порта
EXPOSE 8000

# Запуск приложения через скрипт
CMD ["/app/start.sh"]
