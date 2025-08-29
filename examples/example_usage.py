#!/usr/bin/env python3
"""
Примеры использования Test Code Application API

Этот файл содержит примеры вызовов API для выполнения кода и тестирования.
"""

import requests
import json
import time


class TestCodeAPIClient:
    """Клиент для работы с Test Code Application API"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api/v1"
    
    def health_check(self):
        """Проверка здоровья API"""
        response = requests.post(f"{self.api_base}/health")
        return response.json()
    
    def get_status(self):
        """Получение статуса системы"""
        response = requests.get(f"{self.api_base}/status")
        return response.json()
    
    def get_environments(self):
        """Получение списка доступных окружений"""
        response = requests.get(f"{self.api_base}/environments")
        return response.json()
    
    def execute_code(self, code, lang="python", timeout=10, environment="default"):
        """Выполнение кода"""
        data = {
            "lang": lang,
            "code": code,
            "timeout": timeout,
            "environment": environment
        }
        
        response = requests.post(f"{self.api_base}/execute", json=data)
        return response.json()
    
    def run_tests(self, code, tests, lang="python", timeout=10, environment="default"):
        """Выполнение тестов"""
        data = {
            "lang": lang,
            "code": code,
            "tests": tests,
            "timeout": timeout,
            "environment": environment
        }
        
        response = requests.post(f"{self.api_base}/tests", json=data)
        return response.json()


def example_1_simple_code_execution():
    """Пример 1: Простое выполнение кода"""
    print("=== Пример 1: Простое выполнение кода ===")
    
    client = TestCodeAPIClient()
    
    # Проверяем здоровье API
    health = client.health_check()
    print(f"API статус: {health}")
    
    # Выполняем простой код
    code = """
print("Hello, World!")
print("Python version:", __import__('sys').version)
"""
    
    result = client.execute_code(code, timeout=5)
    
    print(f"Результат выполнения:")
    print(f"  stdout: {result['stdout']}")
    print(f"  stderr: {result['stderr']}")
    print(f"  success: {result['success']}")
    print(f"  execution_time: {result['execution_time']:.3f}s")
    print(f"  memory_used: {result['memory_used']}MB")
    print(f"  cpu_used: {result['cpu_used']}%")
    print()


def example_2_code_with_input():
    """Пример 2: Код с входными данными"""
    print("=== Пример 2: Код с входными данными ===")
    
    client = TestCodeAPIClient()
    
    code = """
name = input()
age = int(input())
print(f"Hello, {name}! You are {age} years old.")
print(f"In 10 years you will be {age + 10} years old.")
"""
    
    # Создаем тесты с разными входными данными
    tests = [
        {"id": 0, "input": "Alice\n25"},
        {"id": 1, "input": "Bob\n30"},
        {"id": 2, "input": "Charlie\n18"}
    ]
    
    result = client.run_tests(code, tests, timeout=10)
    
    print(f"Результаты тестов:")
    for test_result in result['results']:
        print(f"  Тест {test_result['id']}:")
        print(f"    stdout: {test_result['stdout']}")
        print(f"    success: {test_result['success']}")
        print(f"    execution_time: {test_result['execution_time']:.3f}s")
    print(f"Общее время: {result['total_time']:.3f}s")
    print()


def example_3_mathematical_calculations():
    """Пример 3: Математические вычисления"""
    print("=== Пример 3: Математические вычисления ===")
    
    client = TestCodeAPIClient()
    
    code = """
import math

# Вычисление факториала
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)

# Вычисление чисел Фибоначчи
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

# Основная программа
n = int(input())
print(f"Факториал {n} = {factorial(n)}")
print(f"Число Фибоначчи F({n}) = {fibonacci(n)}")
print(f"Квадратный корень {n} = {math.sqrt(n):.4f}")
print(f"Логарифм {n} = {math.log(n):.4f}")
"""
    
    tests = [
        {"id": 0, "input": "5"},
        {"id": 1, "input": "10"},
        {"id": 2, "input": "15"}
    ]
    
    result = client.run_tests(code, tests, timeout=15)
    
    print(f"Результаты математических вычислений:")
    for test_result in result['results']:
        print(f"  Тест {test_result['id']}:")
        print(f"    stdout: {test_result['stdout']}")
        print(f"    success: {test_result['success']}")
        print(f"    execution_time: {test_result['execution_time']:.3f}s")
    print()


def example_4_error_handling():
    """Пример 4: Обработка ошибок"""
    print("=== Пример 4: Обработка ошибок ===")
    
    client = TestCodeAPIClient()
    
    # Код с ошибкой
    code_with_error = """
try:
    result = 10 / 0
    print("Результат:", result)
except ZeroDivisionError as e:
    print("Ошибка деления на ноль:", e)
except Exception as e:
    print("Неожиданная ошибка:", e)
finally:
    print("Блок finally выполнен")
"""
    
    result = client.execute_code(code_with_error, timeout=5)
    
    print(f"Результат выполнения кода с ошибкой:")
    print(f"  stdout: {result['stdout']}")
    print(f"  stderr: {result['stderr']}")
    print(f"  success: {result['success']}")
    print()


def example_5_timeout_handling():
    """Пример 5: Обработка таймаута"""
    print("=== Пример 5: Обработка таймаута ===")
    
    client = TestCodeAPIClient()
    
    # Код, который будет выполняться долго
    long_running_code = """
import time
import sys

print("Начинаю долгое выполнение...")
for i in range(100):
    print(f"Шаг {i}")
    time.sleep(0.1)
    sys.stdout.flush()

print("Выполнение завершено!")
"""
    
    # Устанавливаем короткий таймаут
    result = client.execute_code(long_running_code, timeout=2)
    
    print(f"Результат выполнения с таймаутом:")
    print(f"  stdout: {result['stdout']}")
    print(f"  stderr: {result['stderr']}")
    print(f"  success: {result['success']}")
    print(f"  error_type: {result.get('error_type', 'N/A')}") # TODO: error_type вроде такого нет
    print()


def example_6_different_environments():
    """Пример 6: Разные виртуальные окружения"""
    print("=== Пример 6: Разные виртуальные окружения ===")
    
    client = TestCodeAPIClient()
    
    # Получаем список доступных окружений
    environments = client.get_environments()
    print(f"Доступные окружения: {environments}")
    
    # Код для проверки установленных пакетов
    code = """
try:
    import numpy as np
    print(f"NumPy версия: {np.__version__}")
except ImportError:
    print("NumPy не установлен")

try:
    import pandas as pd
    print(f"Pandas версия: {pd.__version__}")
except ImportError:
    print("Pandas не установлен")

try:
    import matplotlib
    print(f"Matplotlib версия: {matplotlib.__version__}")
except ImportError:
    print("Matplotlib не установлен")
"""
    
    # Тестируем разные окружения
    for env in ["custom-data-science", "py311"]:
        if env in environments:
            print(f"\nТестирование окружения: {env}")
            result = client.execute_code(code, environment=env, timeout=10)
            print(f"  stdout: {result['stdout']}")
            print(f"  success: {result['success']}")
        else:
            print(f"Окружение {env} недоступно")
    print()


def example_7_system_status():
    """Пример 7: Статус системы"""
    print("=== Пример 7: Статус системы ===")
    
    client = TestCodeAPIClient()
    
    # Получаем статус системы
    status = client.get_status()
    
    print(f"Статус системы:")
    print(f"  status: {status['status']}")
    print(f"  workers: {status['workers']}")
    print(f"  queue_length: {status['queue_length']}")
    print(f"  available_environments: {status['available_environments']}")
    print()


def main():
    """Основная функция с примерами"""
    print("Test Code Application - Примеры использования")
    print("=" * 50)
    print()
    
    try:
        # Запускаем примеры
        example_1_simple_code_execution()
        example_2_code_with_input()
        example_3_mathematical_calculations()
        example_4_error_handling()
        example_5_timeout_handling()
        example_6_different_environments()
        example_7_system_status()
        
        print("Все примеры выполнены успешно!")
        
    except requests.exceptions.ConnectionError:
        print("Ошибка: Не удается подключиться к API.")
        print("Убедитесь, что приложение запущено на http://localhost:8000")
        print("Используйте: docker-compose up -d")
        
    except Exception as e:
        print(f"Ошибка при выполнении примеров: {e}")


if __name__ == "__main__":
    main()
