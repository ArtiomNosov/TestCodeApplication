.PHONY: help build run test clean lint format docker-build docker-run docker-stop

# Переменные
APP_NAME = test-code-application
DOCKER_IMAGE = $(APP_NAME):latest
DOCKER_CONTAINER = $(APP_NAME)-container

# Цвета для вывода
GREEN = \033[0;32m
YELLOW = \033[1;33m
RED = \033[0;31m
NC = \033[0m # No Color

help: ## Показать справку по командам
	@echo "$(GREEN)Доступные команды:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-15s$(NC) %s\n", $$1, $$2}'

build: ## Установить зависимости
	@echo "$(GREEN)Установка зависимостей...$(NC)"
	pip install --upgrade pip
	pip install -r requirements.txt

run: ## Запустить приложение локально
	@echo "$(GREEN)Запуск приложения...$(NC)"
	python main.py

test: ## Запустить тесты
	@echo "$(GREEN)Запуск тестов...$(NC)"
	pytest

test-unit: ## Запустить только unit тесты
	@echo "$(GREEN)Запуск unit тестов...$(NC)"
	pytest -m "not integration and not slow"

test-integration: ## Запустить только integration тесты
	@echo "$(GREEN)Запуск integration тестов...$(NC)"
	pytest -m "integration"

test-coverage: ## Запустить тесты с покрытием
	@echo "$(GREEN)Запуск тестов с покрытием...$(NC)"
	pytest --cov=src --cov-report=html --cov-report=term

lint: ## Проверить код линтером
	@echo "$(GREEN)Проверка кода...$(NC)"
	flake8 src/ tests/
	pylint src/ tests/

format: ## Форматировать код
	@echo "$(GREEN)Форматирование кода...$(NC)"
	black src/ tests/
	isort src/ tests/

clean: ## Очистить временные файлы
	@echo "$(GREEN)Очистка временных файлов...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -type d -name "htmlcov" -delete
	rm -rf .coverage

docker-build: ## Собрать Docker образ
	@echo "$(GREEN)Сборка Docker образа...$(NC)"
	docker build -t $(DOCKER_IMAGE) .

docker-run: ## Запустить Docker контейнер
	@echo "$(GREEN)Запуск Docker контейнера...$(NC)"
	docker run -d --name $(DOCKER_CONTAINER) \
		-p 8000:8000 \
		-e MAX_WORKERS=4 \
		-e DEFAULT_TIMEOUT=10 \
		-e MAX_CPU_PERCENT=50 \
		-e MAX_MEMORY_MB=512 \
		$(DOCKER_IMAGE)

docker-stop: ## Остановить Docker контейнер
	@echo "$(GREEN)Остановка Docker контейнера...$(NC)"
	docker stop $(DOCKER_CONTAINER) || true
	docker rm $(DOCKER_CONTAINER) || true

docker-compose-up: ## Запустить с docker-compose
	@echo "$(GREEN)Запуск с docker-compose...$(NC)"
	docker-compose up -d

docker-compose-down: ## Остановить docker-compose
	@echo "$(GREEN)Остановка docker-compose...$(NC)"
	docker-compose down

docker-compose-logs: ## Показать логи docker-compose
	@echo "$(GREEN)Логи docker-compose:$(NC)"
	docker-compose logs -f

dev-setup: ## Настройка окружения для разработки
	@echo "$(GREEN)Настройка окружения для разработки...$(NC)"
	python3.11 -m venv .venvs/app-t
	@echo "$(YELLOW)Активируйте виртуальное окружение:$(NC)"
	@echo "$(YELLOW)source .venvs/app-t/bin/activate  # Linux/Mac$(NC)"
	@echo "$(YELLOW).venvs\\app-t\\Scripts\\activate     # Windows$(NC)"
	@echo "$(YELLOW)Затем выполните: make build$(NC)"

check: ## Проверить код и запустить тесты
	@echo "$(GREEN)Проверка кода...$(NC)"
	$(MAKE) lint
	$(MAKE) test

all: ## Выполнить все проверки
	@echo "$(GREEN)Выполнение всех проверок...$(NC)"
	$(MAKE) clean
	$(MAKE) build
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test
	$(MAKE) docker-build
