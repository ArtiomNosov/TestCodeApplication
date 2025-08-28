"""
Модуль поддержки языков программирования

Этот модуль содержит заглушки и интерфейсы для добавления поддержки
новых языков программирования в Test Code Application.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass
from src.utils.logger import logger


@dataclass
class LanguageInfo:
    """Информация о поддерживаемом языке"""
    name: str
    version: str
    file_extension: str
    interpreter_command: str
    requirements_file: Optional[str] = None
    is_supported: bool = False


class LanguageExecutor(ABC):
    """Абстрактный базовый класс для исполнителей языков"""
    
    @abstractmethod
    def execute(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение кода на языке программирования"""
        pass
    
    @abstractmethod
    def validate_code(self, code: str) -> bool:
        """Валидация кода"""
        pass
    
    @abstractmethod
    def get_language_info(self) -> LanguageInfo:
        """Получение информации о языке"""
        pass


class JavaScriptExecutor(LanguageExecutor):
    """Исполнитель для JavaScript (заглушка)"""
    
    def execute(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение JavaScript кода (заглушка)"""
        logger.warning("JavaScript execution not implemented yet")
        return {
            'stdout': '',
            'stderr': 'JavaScript execution not implemented yet',
            'success': False,
            'memory_used': 0,
            'cpu_used': 0,
            'error_type': 'not_implemented'
        }
    
    def validate_code(self, code: str) -> bool:
        """Валидация JavaScript кода (базовая)"""
        return len(code.strip()) > 0 and 'console.log' in code
    
    def get_language_info(self) -> LanguageInfo:
        """Информация о JavaScript"""
        return LanguageInfo(
            name="javascript",
            version="18.0.0",
            file_extension=".js",
            interpreter_command="node",
            requirements_file="js-requirements.txt",
            is_supported=False
        )


class JavaExecutor(LanguageExecutor):
    """Исполнитель для Java (заглушка)"""
    
    def execute(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение Java кода (заглушка)"""
        logger.warning("Java execution not implemented yet")
        return {
            'stdout': '',
            'stderr': 'Java execution not implemented yet',
            'success': False,
            'memory_used': 0,
            'cpu_used': 0,
            'error_type': 'not_implemented'
        }
    
    def validate_code(self, code: str) -> bool:
        """Валидация Java кода (базовая)"""
        return len(code.strip()) > 0 and 'public class' in code
    
    def get_language_info(self) -> LanguageInfo:
        """Информация о Java"""
        return LanguageInfo(
            name="java",
            version="17.0.0",
            file_extension=".java",
            interpreter_command="java",
            requirements_file="java-requirements.txt",
            is_supported=False
        )


class CppExecutor(LanguageExecutor):
    """Исполнитель для C++ (заглушка)"""
    
    def execute(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение C++ кода (заглушка)"""
        logger.warning("C++ execution not implemented yet")
        return {
            'stdout': '',
            'stderr': 'C++ execution not implemented yet',
            'success': False,
            'memory_used': 0,
            'cpu_used': 0,
            'error_type': 'not_implemented'
        }
    
    def validate_code(self, code: str) -> bool:
        """Валидация C++ кода (базовая)"""
        return len(code.strip()) > 0 and '#include' in code
    
    def get_language_info(self) -> LanguageInfo:
        """Информация о C++"""
        return LanguageInfo(
            name="cpp",
            version="20.0.0",
            file_extension=".cpp",
            interpreter_command="g++",
            requirements_file="cpp-requirements.txt",
            is_supported=False
        )


class LanguageRegistry:
    """Реестр поддерживаемых языков программирования"""
    
    def __init__(self):
        self._executors: Dict[str, LanguageExecutor] = {}
        self._register_default_languages()
    
    def _register_default_languages(self):
        """Регистрация языков по умолчанию"""
        # JavaScript
        js_executor = JavaScriptExecutor()
        self._executors["javascript"] = js_executor
        
        # Java
        java_executor = JavaExecutor()
        self._executors["java"] = java_executor
        
        # C++
        cpp_executor = CppExecutor()
        self._executors["cpp"] = cpp_executor
        
        logger.info("Registered language executors: javascript, java, cpp")
    
    def register_language(self, name: str, executor: LanguageExecutor):
        """Регистрация нового языка"""
        self._executors[name] = executor
        logger.info(f"Registered new language: {name}")
    
    def get_executor(self, language: str) -> Optional[LanguageExecutor]:
        """Получение исполнителя для языка"""
        return self._executors.get(language.lower())
    
    def get_supported_languages(self) -> list:
        """Получение списка поддерживаемых языков"""
        return list(self._executors.keys())
    
    def is_language_supported(self, language: str) -> bool:
        """Проверка поддержки языка"""
        return language.lower() in self._executors
    
    def get_language_info(self, language: str) -> Optional[LanguageInfo]:
        """Получение информации о языке"""
        executor = self.get_executor(language)
        if executor:
            return executor.get_language_info()
        return None


# Глобальный экземпляр реестра языков
language_registry = LanguageRegistry()


def add_language_support(language_name: str, executor: LanguageExecutor):
    """
    Функция для добавления поддержки нового языка
    
    Пример использования:
    
    class MyLanguageExecutor(LanguageExecutor):
        def execute(self, code, timeout, environment, input_data):
            # Реализация выполнения
            pass
        
        def validate_code(self, code):
            # Реализация валидации
            pass
        
        def get_language_info(self):
            return LanguageInfo(
                name="mylang",
                version="1.0.0",
                file_extension=".ml",
                interpreter_command="mylang",
                is_supported=True
            )
    
    # Регистрация языка
    add_language_support("mylang", MyLanguageExecutor())
    """
    language_registry.register_language(language_name, executor)
    logger.info(f"Added support for language: {language_name}")


def get_language_executor(language: str) -> Optional[LanguageExecutor]:
    """Получение исполнителя для указанного языка"""
    return language_registry.get_executor(language)


def is_language_supported(language: str) -> bool:
    """Проверка поддержки языка"""
    return language_registry.is_language_supported(language)


def get_supported_languages() -> list:
    """Получение списка поддерживаемых языков"""
    return language_registry.get_supported_languages()


# Примеры использования заглушек

def example_javascript_usage():
    """Пример использования JavaScript исполнителя"""
    executor = get_language_executor("javascript")
    if executor:
        info = executor.get_language_info()
        print(f"JavaScript info: {info}")
        
        # Попытка выполнения (вернет заглушку)
        result = executor.execute("console.log('Hello')", timeout=5)
        print(f"JavaScript execution result: {result}")


def example_java_usage():
    """Пример использования Java исполнителя"""
    executor = get_language_executor("java")
    if executor:
        info = executor.get_language_info()
        print(f"Java info: {info}")
        
        # Попытка выполнения (вернет заглушку)
        result = executor.execute("public class Test {}", timeout=5)
        print(f"Java execution result: {result}")


if __name__ == "__main__":
    # Демонстрация работы заглушек
    print("Supported languages:", get_supported_languages())
    print()
    
    example_javascript_usage()
    print()
    
    example_java_usage()
    print()
    
    # Проверка поддержки языков
    for lang in ["python", "javascript", "java", "cpp", "rust"]:
        supported = is_language_supported(lang)
        print(f"Language {lang}: {'Supported' if supported else 'Not supported'}")
