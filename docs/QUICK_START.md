# 🚀 Быстрый старт Test Code Application

## 📋 Предварительные требования

- Docker и Docker Compose
- 512MB RAM (минимум)
- 1 CPU core (минимум)

## ⚡ Быстрый запуск

### 1. Клонирование и запуск

```bash
# Клонирование репозитория
git clone <repository-url>
cd test-code-application

# Запуск с Docker Compose
docker-compose up -d

# Проверка статуса
docker-compose ps
```

### 2. Проверка работоспособности

```bash
# Проверка здоровья API
curl -X POST "http://localhost:8000/api/v1/health"

# Проверка статуса системы
curl -X GET "http://localhost:8000/api/v1/status"
```

### 3. Тестирование API

#### Выполнение простого кода

```bash
curl -X POST "http://localhost:8000/api/v1/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "lang": "python",
    "code": "print(\"Hello, World!\")",
    "timeout": 10,
    "environment": "default"
  }'
```

#### Выполнение тестов

```bash
curl -X POST "http://localhost:8000/api/v1/tests" \
  -H "Content-Type: application/json" \
  -d '{
    "lang": "python",
    "code": "name = input(); print(f\"Hello, {name}!\")",
    "tests": [
      {"id": 0, "input": "Alice"},
      {"id": 1, "input": "Bob"}
    ],
    "timeout": 10,
    "environment": "default"
  }'
```

## 📚 Документация API

После запуска приложения документация доступна по адресам:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔧 Конфигурация

### Переменные окружения

```bash
# Основные настройки
MAX_WORKERS=4                    # Количество воркеров
DEFAULT_TIMEOUT=10              # Таймаут по умолчанию (сек)
DEFAULT_ENVIRONMENT=default     # Окружение по умолчанию

# Безопасность
MAX_CPU_PERCENT=50              # Максимальное использование CPU (%)
MAX_MEMORY_MB=512               # Максимальное использование памяти (МБ)
MAX_EXECUTION_TIME=30           # Максимальное время выполнения (сек)
```

### Виртуальные окружения

Доступные окружения:
- `default` - базовые зависимости
- `py39` - Python 3.9
- `py310` - Python 3.10
- `py311` - Python 3.11
- `custom-data-science` - для data science

## 🧪 Примеры использования

Запустите примеры внутри контейнера:

```bash
# Запуск примеров
docker exec test-code-app python examples/example_usage.py

# Просмотр логов
docker-compose logs -f
```

## 🐳 Docker команды

```bash
# Сборка образа
docker build -t test-code-application .

# Запуск контейнера
docker run -d --name test-code-app -p 8000:8000 test-code-application

# Остановка контейнера
docker stop test-code-app && docker rm test-code-app

# Просмотр логов
docker logs test-code-app
```

## 🚨 Устранение неполадок

### Проблема: API не отвечает
```bash
# Проверка статуса контейнера
docker ps

# Перезапуск
docker-compose restart
```

### Проблема: NumPy не работает
```bash
# Используйте базовое окружение
"environment": "default"

# Или увеличьте ресурсы в docker-compose.yml
```

### Проблема: Таймауты
```bash
# Увеличьте таймаут
"timeout": 30

# Или настройте переменную окружения
DEFAULT_TIMEOUT=30
```

## 📊 Мониторинг

### Статус системы
```bash
curl -X GET "http://localhost:8000/api/v1/status"
```

### Доступные окружения
```bash
curl -X GET "http://localhost:8000/api/v1/environments"
```

### Логи
```bash
# Docker Compose
docker-compose logs -f

# Docker
docker logs test-code-app
```

## 🔒 Безопасность

Приложение работает в изолированном контейнере с:
- Ограничениями CPU и памяти
- Временной файловой системой
- Отключенным сетевым доступом
- Ограниченными системными вызовами

## 📞 Поддержка

- **Документация**: README.md
- **Развертывание**: DEPLOYMENT.md
- **Расширение языков**: LANGUAGE_EXTENSION.md
- **Результаты тестирования**: TESTING_RESULTS.md

## 🎯 Что дальше?

1. **Изучите API** через Swagger UI
2. **Протестируйте примеры** из examples/example_usage.py
3. **Настройте окружение** под ваши нужды
4. **Добавьте новые языки** следуя LANGUAGE_EXTENSION.md
5. **Разверните в продакшене** используя DEPLOYMENT.md

---

**Примечание**: Это приложение предназначено для безопасного выполнения кода в изолированной среде. Не используйте его для выполнения недоверенного кода в продакшене без дополнительных мер безопасности.
