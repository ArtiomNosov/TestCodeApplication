# Test Code Application

Контейнеризованное API-приложение для безопасного исполнения и тестирования кода на Python с заготовками для других языков программирования.

## 🚀 Основные возможности

- **Безопасное выполнение кода** с изоляцией процессов и ограничениями ресурсов
- **Поддержка виртуальных окружений** с различными наборами зависимостей
- **Параллельная обработка** через настраиваемый пул воркеров
- **API для выполнения кода** и **запуска тестов**
- **Контейнеризация** с Docker для простого развертывания
- **Мониторинг и логирование** выполнения задач

## 🏗️ Архитектура

```
/app
├── main.py                 # FastAPI приложение
├── requirements/           # Наборы зависимостей
├── src/
│   ├── api/              # API роуты и модели
│   ├── core/             # Основная логика (executor, queue)
│   ├── environments/     # Управление виртуальными окружениями
│   └── utils/            # Конфигурация и логирование
├── tests/                # Тесты
├── Dockerfile            # Docker образ
├── docker-compose.yml    # Локальная разработка
└── Makefile             # Управление проектом
```

## 📋 Требования

- Python 3.11+
- Docker и Docker Compose
- 512MB RAM (минимум)
- 1 CPU core (минимум)

## 🚀 Быстрый старт

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd test-code-application
```

### 2. Запуск с Docker Compose (рекомендуется)

```bash
# Сборка и запуск
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f
```

### 3. Локальная разработка

```bash
# Создание виртуального окружения
make dev-setup
source .venv/bin/activate  # Linux/Mac
# или
.venv\Scripts\activate     # Windows

# Установка зависимостей
make build

# Запуск приложения
make run
```

## 🔧 Конфигурация

### Переменные окружения

```bash
# Основные настройки
MAX_WORKERS=4                    # Количество воркеров
DEFAULT_TIMEOUT=10              # Таймаут по умолчанию (сек)
DEFAULT_LANG_VERSION=3.11       # Версия Python по умолчанию
DEFAULT_ENVIRONMENT=default     # Окружение по умолчанию

# Безопасность
MAX_CPU_PERCENT=50              # Максимальное использование CPU (%)
MAX_MEMORY_MB=512               # Максимальное использование памяти (МБ)
MAX_EXECUTION_TIME=30           # Максимальное время выполнения (сек)
ENABLE_NETWORK=false            # Разрешить сетевой доступ

# Пути
REQUIREMENTS_DIR=/app/requirements  # Директория с requirements
TEMP_DIR=/tmp/code_execution        # Временная директория
LOG_LEVEL=INFO                      # Уровень логирования
```

### Виртуальные окружения

Приложение автоматически создает виртуальные окружения на основе файлов в `requirements/`:

- `default.txt` - базовые зависимости
- `py39.txt` - для Python 3.9
- `py310.txt` - для Python 3.10
- `py311.txt` - для Python 3.11
- `custom-*.txt` - пользовательские наборы

## 📚 API Документация

После запуска приложения документация доступна по адресам:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Основные эндпоинты

#### POST /api/v1/execute
Выполнение кода на Python.

**Запрос:**
```json
{
  "lang": "python",
  "code": "print('Hello, World!')",
  "timeout": 10,
  "lang_version": "3.11",
  "environment": "default"
}
```

**Ответ:**
```json
{
  "stdout": "Hello, World!",
  "stderr": "",
  "execution_time": 0.05,
  "memory_used": 64,
  "cpu_used": 25.0,
  "success": true
}
```

#### POST /api/v1/tests
Выполнение тестов для кода.

**Запрос:**
```json
{
  "lang": "python",
  "code": "name = input(); print(f'Hello, {name}!')",
  "tests": [
    {"id": 0, "input": "Alice"},
    {"id": 1, "input": "Bob"}
  ],
  "timeout": 10,
  "environment": "default"
}
```

**Ответ:**
```json
{
  "results": [
    {
      "id": 0,
      "stdout": "Hello, Alice!",
      "stderr": "",
      "execution_time": 0.05,
      "success": true
    },
    {
      "id": 1,
      "stdout": "Hello, Bob!",
      "stderr": "",
      "execution_time": 0.04,
      "success": true
    }
  ],
  "total_time": 0.09
}
```

#### GET /api/v1/status
Статус системы и пула воркеров.

#### GET /api/v1/environments
Список доступных виртуальных окружений.

## 🧪 Тестирование

### Запуск тестов

```bash
# Все тесты
make test

# Только unit тесты
make test-unit

# Только integration тесты
make test-integration

# Тесты с покрытием
make test-coverage
```

### Структура тестов

- `tests/test_executor.py` - тесты исполнителя кода
- `tests/test_environments.py` - тесты управления окружениями
- `tests/test_queue.py` - тесты очереди задач
- `tests/test_api.py` - тесты API эндпоинтов

## 🐳 Docker

### Сборка образа

```bash
make docker-build
```

### Запуск контейнера

```bash
make docker-run
```

### Остановка контейнера

```bash
make docker-stop
```

### Docker Compose

```bash
# Запуск
make docker-compose-up

# Остановка
make docker-compose-down

# Логи
make docker-compose-logs
```

## 🔒 Безопасность

### Изоляция выполнения

- Каждый код выполняется в отдельном процессе
- Ограничения CPU и памяти через cgroups
- Временная файловая система для каждого выполнения
- Отключение сетевого доступа по умолчанию
- Ограничение системных вызовов

### Ограничения ресурсов

- **CPU**: настраивается через `MAX_CPU_PERCENT`
- **Память**: настраивается через `MAX_MEMORY_MB`
- **Время**: настраивается через `MAX_EXECUTION_TIME`
- **Файлы**: ограничение количества открытых файлов

## 📊 Мониторинг

### Логирование

Структурированные логи с уровнями:
- `INFO` - основная информация о работе
- `WARNING` - предупреждения и события безопасности
- `ERROR` - ошибки выполнения

### Метрики

- Время выполнения кода
- Использование памяти и CPU
- Количество активных воркеров
- Длина очереди задач
- Статистика ошибок

## 🚧 Расширение функциональности

### Добавление нового языка

1. Добавить язык в `src/api/models.py`:
```python
class Language(str, Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"  # Новый язык
```

2. Создать исполнитель в `src/core/executor.py`:
```python
def execute_javascript(self, code: str, timeout: int) -> ExecutionResult:
    # Реализация для JavaScript
    pass
```

3. Обновить API роуты в `src/api/routes.py`

### Добавление нового окружения

1. Создать файл `requirements/custom-env.txt`
2. Добавить зависимости
3. Окружение автоматически станет доступным

## 🐛 Устранение неполадок

### Частые проблемы

1. **Ошибка создания venv**: проверьте права доступа к `/tmp`
2. **Таймаут выполнения**: увеличьте `DEFAULT_TIMEOUT`
3. **Нехватка памяти**: увеличьте `MAX_MEMORY_MB`
4. **Медленная работа**: увеличьте `MAX_WORKERS`

### Логи

```bash
# Docker контейнер
docker logs <container-name>

# Docker Compose
docker-compose logs -f

# Локальный запуск
# Логи выводятся в консоль
```

## 📝 Лицензия

MIT License

## 🤝 Вклад в проект

1. Fork репозитория
2. Создайте feature branch
3. Внесите изменения
4. Добавьте тесты
5. Создайте Pull Request

## 📞 Поддержка

- Создайте Issue для багов
- Обсудите новые функции в Discussions
- Обратитесь к документации API

---

**Примечание**: Это приложение предназначено для безопасного выполнения кода в изолированной среде. Не используйте его для выполнения недоверенного кода в продакшене без дополнительных мер безопасности.
