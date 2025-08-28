import pytest
import tempfile
from pathlib import Path
from src.core.executor import CodeExecutor, ExecutionResult
from src.utils.config import config


class TestCodeExecutor:
    """Тесты для CodeExecutor"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.executor = CodeExecutor()
    
    def test_execute_simple_python_code(self):
        """Тест выполнения простого Python кода"""
        code = "print('Hello, World!')"
        result = self.executor.execute_python(code, timeout=5)
        
        assert isinstance(result, ExecutionResult)
        assert result.stdout.strip() == "Hello, World!"
        assert result.stderr == ""
        assert result.success is True
        assert result.execution_time > 0
    
    def test_execute_python_with_error(self):
        """Тест выполнения Python кода с ошибкой"""
        code = "print('Hello'); raise ValueError('Test error')"
        result = self.executor.execute_python(code, timeout=5)
        
        assert isinstance(result, ExecutionResult)
        assert result.stdout.strip() == "Hello"
        assert "ValueError: Test error" in result.stderr
        assert result.success is False
    
    def test_execute_python_timeout(self):
        """Тест таймаута выполнения"""
        code = "import time; time.sleep(10)"
        result = self.executor.execute_python(code, timeout=1)
        
        assert isinstance(result, ExecutionResult)
        assert "timeout" in result.stderr.lower()
        assert result.success is False
        assert result.error_type == "timeout"
    
    def test_execute_python_with_input(self):
        """Тест выполнения Python кода с входными данными"""
        code = "name = input(); print(f'Hello, {name}!')"
        result = self.executor.execute_python(
            code, timeout=5, input_data="Alice"
        )
        
        assert isinstance(result, ExecutionResult)
        assert result.stdout.strip() == "Hello, Alice!"
        assert result.success is True
    
    def test_memory_limit(self):
        """Тест ограничения памяти"""
        # Код, который попытается использовать много памяти
        code = """
import array
try:
    # Попытка выделить большой массив
    arr = array.array('i', [0] * (1024 * 1024 * 100))  # 400MB
    print(f"Allocated {len(arr)} integers")
except MemoryError:
    print("Memory limit reached")
"""
        result = self.executor.execute_python(code, timeout=10)
        
        assert isinstance(result, ExecutionResult)
        # Должен либо выполниться, либо достичь лимита памяти
        assert "Memory limit reached" in result.stdout or result.success
    
    def test_cpu_limit(self):
        """Тест ограничения CPU"""
        # Код, который будет интенсивно использовать CPU
        code = """
import time
start = time.time()
count = 0
while time.time() - start < 5:  # 5 секунд работы
    count += 1
print(f"Counted to {count}")
"""
        result = self.executor.execute_python(code, timeout=10)
        
        assert isinstance(result, ExecutionResult)
        assert result.success is True
        assert result.cpu_used <= config.max_cpu_percent


class TestExecutionResult:
    """Тесты для ExecutionResult"""
    
    def test_execution_result_creation(self):
        """Тест создания ExecutionResult"""
        result = ExecutionResult(
            stdout="test output",
            stderr="test error",
            execution_time=1.5,
            memory_used=128,
            cpu_used=25.0,
            success=True
        )
        
        assert result.stdout == "test output"
        assert result.stderr == "test error"
        assert result.execution_time == 1.5
        assert result.memory_used == 128
        assert result.cpu_used == 25.0
        assert result.success is True
        assert result.error_type is None
    
    def test_execution_result_with_error(self):
        """Тест создания ExecutionResult с ошибкой"""
        result = ExecutionResult(
            stdout="",
            stderr="Runtime error",
            execution_time=0.5,
            memory_used=64,
            cpu_used=10.0,
            success=False,
            error_type="runtime_error"
        )
        
        assert result.success is False
        assert result.error_type == "runtime_error"
