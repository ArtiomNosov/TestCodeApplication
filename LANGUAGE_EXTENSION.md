# Расширение поддержки языков программирования

## 🎯 Обзор

Test Code Application поддерживает модульную архитектуру для добавления новых языков программирования. В текущей версии полностью реализована поддержка Python, а для других языков предоставлены заглушки и интерфейсы.

## 🏗️ Архитектура поддержки языков

### Основные компоненты

1. **LanguageExecutor** - абстрактный базовый класс для всех исполнителей
2. **LanguageRegistry** - реестр зарегистрированных языков
3. **LanguageInfo** - информация о языке программирования
4. **Интеграция с API** - автоматическое подключение новых языков

### Структура файлов

```
src/
├── core/
│   ├── executor.py          # Python исполнитель
│   ├── language_support.py  # Система поддержки языков
│   └── queue.py            # Очередь задач
├── api/
│   ├── models.py           # Модели API (включая Language enum)
│   └── routes.py          # API роуты
└── environments/
    └── manager.py         # Управление окружениями
```

## 🚀 Добавление нового языка

### Шаг 1: Создание исполнителя

Создайте новый класс, наследующий от `LanguageExecutor`:

```python
from src.core.language_support import LanguageExecutor, LanguageInfo
from src.utils.logger import logger

class RustExecutor(LanguageExecutor):
    """Исполнитель для Rust"""
    
    def execute(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение Rust кода"""
        try:
            # Создание временного файла
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.rs',
                dir=self.temp_dir,
                delete=False
            ) as temp_file:
                temp_file.write(code)
                temp_file_path = temp_file.name
            
            # Компиляция и выполнение
            compile_result = subprocess.run(
                ['rustc', temp_file_path, '-o', f"{temp_file_path}.exe"],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            if compile_result.returncode != 0:
                return {
                    'stdout': '',
                    'stderr': compile_result.stderr,
                    'success': False,
                    'memory_used': 0,
                    'cpu_used': 0,
                    'error_type': 'compilation_error'
                }
            
            # Выполнение скомпилированного кода
            exec_result = subprocess.run(
                [f"{temp_file_path}.exe"],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            return {
                'stdout': exec_result.stdout,
                'stderr': exec_result.stderr,
                'success': exec_result.returncode == 0,
                'memory_used': self._get_process_memory(exec_result.pid),
                'cpu_used': self._get_process_cpu(exec_result.pid),
                'error_type': None
            }
            
        except Exception as e:
            return {
                'stdout': '',
                'stderr': f'Execution error: {str(e)}',
                'success': False,
                'memory_used': 0,
                'cpu_used': 0,
                'error_type': 'execution_error'
            }
        finally:
            # Очистка временных файлов
            self._cleanup_temp_files(temp_file_path)
    
    def validate_code(self, code: str) -> bool:
        """Валидация Rust кода"""
        # Базовая проверка
        if not code.strip():
            return False
        
        # Проверка наличия функции main
        if 'fn main()' not in code:
            return False
        
        # Проверка синтаксиса (можно расширить)
        return True
    
    def get_language_info(self) -> LanguageInfo:
        """Информация о Rust"""
        return LanguageInfo(
            name="rust",
            version="1.70.0",
            file_extension=".rs",
            interpreter_command="rustc",
            requirements_file="rust-requirements.txt",
            is_supported=True
        )
```

### Шаг 2: Регистрация языка

Добавьте регистрацию в `src/core/language_support.py`:

```python
# В методе _register_default_languages класса LanguageRegistry
def _register_default_languages(self):
    """Регистрация языков по умолчанию"""
    # Существующие языки...
    
    # Rust
    rust_executor = RustExecutor()
    self._executors["rust"] = rust_executor
    
    logger.info("Registered language executors: javascript, java, cpp, rust")
```

### Шаг 3: Обновление API моделей

Добавьте язык в `src/api/models.py`:

```python
class Language(str, Enum):
    """Поддерживаемые языки программирования"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    JAVA = "java"
    CPP = "cpp"
    RUST = "rust"  # Новый язык
```

### Шаг 4: Обновление API роутов

Обновите `src/api/routes.py` для поддержки нового языка:

```python
@router.post("/execute", response_model=ExecuteResponse)
async def execute_code(request: ExecuteRequest) -> ExecuteResponse:
    """Выполнение кода"""
    try:
        # Получение исполнителя для языка
        executor = get_language_executor(request.lang)
        if not executor:
            raise HTTPException(
                status_code=400,
                detail=f"Язык {request.lang} не поддерживается"
            )
        
        # Проверка поддержки языка
        if not executor.get_language_info().is_supported:
            raise HTTPException(
                status_code=400,
                detail=f"Язык {request.lang} пока не полностью реализован"
            )
        
        # Выполнение кода
        result = executor.execute(
            code=request.code,
            timeout=request.timeout or config.default_timeout,
            environment=request.environment or config.default_environment,
            input_data=request.input_data
        )
        
        return ExecuteResponse(
            stdout=result['stdout'],
            stderr=result['stderr'],
            execution_time=result.get('execution_time', 0),
            memory_used=result.get('memory_used', 0),
            cpu_used=result.get('cpu_used', 0),
            success=result.get('success', False)
        )
        
    except Exception as e:
        logger.error(f"Error executing code: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

### Шаг 5: Создание requirements файла

Создайте файл зависимостей для языка в `requirements/`:

```txt
# requirements/rust-requirements.txt
# Зависимости для Rust (если нужны)
# В случае Rust обычно не требуются дополнительные зависимости
```

## 🔧 Интеграция с существующей системой

### Автоматическое подключение

Новые языки автоматически становятся доступными через:

1. **API эндпоинт `/execute`** - выполнение кода
2. **API эндпоинт `/tests`** - выполнение тестов
3. **API эндпоинт `/languages`** - список поддерживаемых языков

### Управление окружениями

Для языков, требующих специальных окружений:

```python
class RustExecutor(LanguageExecutor):
    def __init__(self):
        super().__init__()
        self.rustup_path = "/usr/local/bin/rustup"
        self.cargo_path = "/usr/local/bin/cargo"
    
    def setup_environment(self, environment: str):
        """Настройка Rust окружения"""
        # Проверка установки Rust
        if not os.path.exists(self.rustup_path):
            raise RuntimeError("Rust не установлен")
        
        # Настройка версии Rust
        if environment == "nightly":
            subprocess.run([self.rustup_path, "default", "nightly"], check=True)
        elif environment == "stable":
            subprocess.run([self.rustup_path, "default", "stable"], check=True)
```

## 🧪 Тестирование нового языка

### Создание тестов

```python
# tests/test_rust_executor.py
import pytest
from src.core.language_support import get_language_executor

class TestRustExecutor:
    """Тесты для Rust исполнителя"""
    
    def test_rust_code_execution(self):
        """Тест выполнения Rust кода"""
        executor = get_language_executor("rust")
        assert executor is not None
        
        code = """
fn main() {
    println!("Hello, Rust!");
}
"""
        
        result = executor.execute(code, timeout=10)
        assert result['success'] is True
        assert "Hello, Rust!" in result['stdout']
    
    def test_rust_code_validation(self):
        """Тест валидации Rust кода"""
        executor = get_language_executor("rust")
        
        # Валидный код
        valid_code = "fn main() { println!(\"test\"); }"
        assert executor.validate_code(valid_code) is True
        
        # Невалидный код
        invalid_code = "println!(\"test\")"
        assert executor.validate_code(invalid_code) is False
```

### Запуск тестов

```bash
# Тесты для конкретного языка
pytest tests/test_rust_executor.py -v

# Все тесты
pytest -v
```

## 📋 Требования к реализации

### Обязательные методы

1. **`execute()`** - выполнение кода
2. **`validate_code()`** - валидация кода
3. **`get_language_info()`** - информация о языке

### Рекомендуемые возможности

1. **Обработка ошибок** - компиляция, выполнение, таймаут
2. **Метрики ресурсов** - память, CPU, время выполнения
3. **Входные данные** - поддержка stdin для тестов
4. **Очистка ресурсов** - удаление временных файлов
5. **Логирование** - детальные логи выполнения

### Безопасность

1. **Изоляция процессов** - выполнение в отдельном процессе
2. **Ограничения ресурсов** - CPU, память, время
3. **Файловая система** - временная директория с ограничениями
4. **Сетевой доступ** - отключение по умолчанию

## 🌟 Примеры реализации

### Go исполнитель

```python
class GoExecutor(LanguageExecutor):
    def execute(self, code, timeout, environment, input_data):
        # Создание временного модуля
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.go',
            dir=self.temp_dir,
            delete=False
        ) as temp_file:
            temp_file.write(code)
            temp_file_path = temp_file.name
        
        try:
            # Выполнение Go кода
            result = subprocess.run(
                ['go', 'run', temp_file_path],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            return {
                'stdout': result.stdout,
                'stderr': result.stderr,
                'success': result.returncode == 0,
                'memory_used': 0,  # Go не предоставляет детальную информацию
                'cpu_used': 0,
                'error_type': None
            }
        finally:
            self._cleanup_temp_files(temp_file_path)
```

### Node.js исполнитель

```python
class NodeJSExecutor(LanguageExecutor):
    def execute(self, code, timeout, environment, input_data):
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.js',
            dir=self.temp_dir,
            delete=False
        ) as temp_file:
            temp_file.write(code)
            temp_file_path = temp_file.name
        
        try:
            result = subprocess.run(
                ['node', temp_file_path],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            return {
                'stdout': result.stdout,
                'stderr': result.stderr,
                'success': result.returncode == 0,
                'memory_used': 0,
                'cpu_used': 0,
                'error_type': None
            }
        finally:
            self._cleanup_temp_files(temp_file_path)
```

## 🔄 Обновление существующих языков

### Добавление новых возможностей

```python
class PythonExecutor(LanguageExecutor):
    def execute_with_dependencies(self, code, requirements, timeout):
        """Выполнение Python кода с установкой зависимостей"""
        # Создание временного requirements.txt
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.txt',
            dir=self.temp_dir,
            delete=False
        ) as req_file:
            req_file.write(requirements)
            req_file_path = req_file.name
        
        try:
            # Установка зависимостей
            subprocess.run([
                'pip', 'install', '-r', req_file_path
            ], check=True, capture_output=True)
            
            # Выполнение кода
            return self.execute(code, timeout)
        finally:
            self._cleanup_temp_files(req_file_path)
```

### Улучшение валидации

```python
def validate_code(self, code: str) -> bool:
    """Расширенная валидация Python кода"""
    if not code.strip():
        return False
    
    # Проверка синтаксиса
    try:
        ast.parse(code)
    except SyntaxError:
        return False
    
    # Проверка на опасные операции
    dangerous_imports = [
        'os', 'subprocess', 'sys', 'importlib',
        'builtins', 'eval', 'exec'
    ]
    
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in dangerous_imports:
                    return False
        elif isinstance(node, ast.ImportFrom):
            if node.module in dangerous_imports:
                return False
    
    return True
```

## 📚 Дополнительные ресурсы

### Документация

- [FastAPI документация](https://fastapi.tiangolo.com/)
- [Python subprocess](https://docs.python.org/3/library/subprocess.html)
- [Docker безопасность](https://docs.docker.com/engine/security/)

### Примеры проектов

- [Judge0](https://github.com/judge0/judge0) - система выполнения кода
- [Piston](https://github.com/engineer-man/piston) - API для выполнения кода
- [CodeX](https://github.com/codex-team/codex) - платформа для программирования

### Сообщество

- GitHub Issues для вопросов и предложений
- Discussions для обсуждения новых функций
- Pull Requests для улучшений

## 🎉 Заключение

Система поддержки языков в Test Code Application спроектирована для максимальной гибкости и простоты расширения. Следуя этим инструкциям, вы можете легко добавить поддержку любого языка программирования.

Помните о важности безопасности и тестирования при реализации новых исполнителей. Каждый новый язык должен проходить тщательное тестирование перед использованием в продакшене.
