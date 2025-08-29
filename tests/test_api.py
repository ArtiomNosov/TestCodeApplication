import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from src.api.models import ExecuteRequest, TestsRequest, TestCase
from main import app


class TestAPIEndpoints:
    """Тесты для API эндпоинтов"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.client = TestClient(app)
    
    def test_root_endpoint(self):
        """Тест корневого эндпоинта"""
        response = self.client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Test Code Application API"
        assert data["version"] == "1.0.0"
        assert "/docs" in data["docs"]
    
    def test_health_check(self):
        """Тест проверки здоровья системы"""
        response = self.client.post("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
    
    def test_get_environments(self):
        """Тест получения списка окружений"""
        with patch('src.api.routes.env_manager') as mock_env_manager:
            mock_env_manager.get_available_environments.return_value = [
                "default", "py39", "py311"
            ]
            
            response = self.client.get("/api/v1/environments")
            
            assert response.status_code == 200
            data = response.json()
            assert "default" in data
            assert "py39" in data
            assert "py311" in data
    
    def test_get_status(self):
        """Тест получения статуса системы"""
        with patch('src.api.routes.worker_pool') as mock_worker_pool, \
             patch('src.api.routes.env_manager') as mock_env_manager:
            
            # Создаем асинхронный мок
            async def mock_get_status():
                return {
                    'active_workers': 2,
                    'queue': {'queue_length': 5}
                }
            
            mock_worker_pool.get_status = mock_get_status
            mock_env_manager.get_available_environments.return_value = ["default"]
            
            response = self.client.get("/api/v1/status")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "running"
            assert data["workers"] == 2
            assert data["queue_length"] == 5
            assert "default" in data["available_environments"]


class TestExecuteEndpoint:
    """Тесты для эндпоинта выполнения кода"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.client = TestClient(app)
    
    @patch('src.api.routes.code_executor')
    @patch('src.api.routes.env_manager')
    def test_execute_python_code_success(self, mock_env_manager, mock_executor):
        """Тест успешного выполнения Python кода"""
        # Мок для менеджера окружений
        mock_env_manager.get_available_environments.return_value = ["default"]
        
        # Мок для исполнителя кода
        mock_result = MagicMock()
        mock_result.stdout = "Hello, World!"
        mock_result.stderr = ""
        mock_result.execution_time = 0.1
        mock_result.memory_used = 64
        mock_result.cpu_used = 25.0
        mock_result.success = True
        mock_executor.execute_python.return_value = mock_result
        
        # Запрос на выполнение кода
        request_data = {
            "lang": "python",
            "code": "print('Hello, World!')",
            "timeout": 10,
            "environment": "default"
        }
        
        response = self.client.post("/api/v1/execute", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["stdout"] == "Hello, World!"
        assert data["stderr"] == ""
        assert data["success"] is True
        assert data["execution_time"] == 0.1
        assert data["memory_used"] == 64
        assert data["cpu_used"] == 25.0
    
    def test_execute_unsupported_language(self):
        """Тест выполнения кода на неподдерживаемом языке"""
        request_data = {
            "lang": "javascript",
            "code": "console.log('test')",
            "timeout": 10
        }
        
        response = self.client.post("/api/v1/execute", json=request_data)
        
        # FastAPI возвращает 422 для ошибок валидации
        assert response.status_code == 422
        data = response.json()
        # Проверяем, что ошибка связана с enum валидацией
        assert "enum" in str(data["detail"])
    
    def test_execute_invalid_timeout(self):
        """Тест выполнения с некорректным таймаутом"""
        request_data = {
            "lang": "python",
            "code": "print('test')",
            "timeout": 0  # Некорректное значение
        }
        
        response = self.client.post("/api/v1/execute", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_execute_empty_code(self):
        """Тест выполнения пустого кода"""
        request_data = {
            "lang": "python",
            "code": "",  # Пустой код
            "timeout": 10
        }
        
        response = self.client.post("/api/v1/execute", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_execute_nonexistent_environment(self):
        """Тест выполнения с несуществующим окружением"""
        # Используем реальные данные - окружение "nonexistent" не существует
        request_data = {
            "lang": "python",
            "code": "print('test')",
            "timeout": 10,
            "environment": "nonexistent"
        }
        
        response = self.client.post("/api/v1/execute", json=request_data)
        
        # Пока ожидаем 500, чтобы понять, что происходит
        assert response.status_code == 500
        data = response.json()
        # Проверяем, что есть детали ошибки
        assert "detail" in data


class TestTestsEndpoint:
    """Тесты для эндпоинта выполнения тестов"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.client = TestClient(app)
    
    @patch('src.api.routes.code_executor')
    @patch('src.api.routes.env_manager')
    def test_run_tests_success(self, mock_env_manager, mock_executor):
        """Тест успешного выполнения тестов"""
        # Мок для менеджера окружений
        mock_env_manager.get_available_environments.return_value = ["default"]
        
        # Мок для исполнителя кода
        mock_result = MagicMock()
        mock_result.stdout = "Test passed"
        mock_result.stderr = ""
        mock_result.execution_time = 0.1
        mock_result.success = True
        mock_executor.execute_python.return_value = mock_result
        
        # Запрос на выполнение тестов
        request_data = {
            "lang": "python",
            "code": "name = input(); print(f'Hello, {name}!')",
            "tests": [
                {"id": 0, "input": "Alice"},
                {"id": 1, "input": "Bob"}
            ],
            "timeout": 10,
            "environment": "default"
        }
        
        response = self.client.post("/api/v1/tests", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 2
        assert data["total_time"] > 0
        
        # Проверяем результаты тестов
        for result in data["results"]:
            assert result["stdout"] == "Test passed"
            assert result["success"] is True
    
    def test_run_tests_no_tests(self):
        """Тест выполнения тестов без тестовых случаев"""
        request_data = {
            "lang": "python",
            "code": "print('test')",
            "tests": [],  # Пустой список тестов
            "timeout": 10
        }
        
        response = self.client.post("/api/v1/tests", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_run_tests_too_many_tests(self):
        """Тест выполнения слишком большого количества тестов"""
        # Создаем список из 101 теста
        tests = [{"id": i, "input": f"input_{i}"} for i in range(101)]
        
        request_data = {
            "lang": "python",
            "code": "print('test')",
            "tests": tests,
            "timeout": 10
        }
        
        response = self.client.post("/api/v1/tests", json=request_data)
        
        assert response.status_code == 422  # Validation error


class TestAPIValidation:
    """Тесты валидации API"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.client = TestClient(app)
    
    def test_execute_request_validation(self):
        """Тест валидации запроса на выполнение"""
        # Тест с корректными данными
        valid_request = ExecuteRequest(
            lang="python",
            code="print('test')",
            timeout=10,
            environment="default"
        )
        
        assert valid_request.lang == "python"
        assert valid_request.code == "print('test')"
        assert valid_request.timeout == 10
    
    def test_tests_request_validation(self):
        """Тест валидации запроса на выполнение тестов"""
        # Тест с корректными данными
        test_cases = [
            TestCase(id=0, input="test1"),
            TestCase(id=1, input="test2")
        ]
        
        valid_request = TestsRequest(
            lang="python",
            code="print('test')",
            tests=test_cases,
            timeout=10
        )
        
        assert valid_request.lang == "python"
        assert len(valid_request.tests) == 2
        assert valid_request.tests[0].id == 0
        assert valid_request.tests[1].input == "test2"
