from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from enum import Enum


class Language(str, Enum):
    """Поддерживаемые языки программирования"""
    PYTHON = "python"
    # Заглушки для будущих языков
    # JAVASCRIPT = "javascript"  # Временно отключено
    # JAVA = "java"              # Временно отключено
    # CPP = "cpp"                # Временно отключено


class TestCase(BaseModel):
    """Тестовый случай"""
    id: int = Field(..., description="Уникальный идентификатор теста")
    input: str = Field(..., description="Входные данные для теста")
    
    # Указываем Pytest, что это не тест
    __test__ = False


class ExecuteRequest(BaseModel):
    """Запрос на выполнение кода"""
    lang: Language = Field(..., description="Язык программирования")
    code: str = Field(..., description="Код для выполнения")
    timeout: Optional[int] = Field(None, description="Таймаут выполнения в секундах")
    lang_version: Optional[str] = Field(None, description="Версия языка")
    environment: Optional[str] = Field(None, description="Виртуальное окружение")
    
    @field_validator('timeout')
    @classmethod
    def validate_timeout(cls, v):
        if v is not None and (v < 1 or v > 300):
            raise ValueError('Timeout должен быть от 1 до 300 секунд')
        return v
    
    @field_validator('code')
    @classmethod
    def validate_code(cls, v):
        if not v.strip():
            raise ValueError('Код не может быть пустым')
        if len(v) > 10000:
            raise ValueError('Код слишком длинный (максимум 10000 символов)')
        return v


class ExecuteResponse(BaseModel):
    """Ответ на выполнение кода"""
    stdout: str = Field(..., description="Стандартный вывод")
    stderr: str = Field(..., description="Стандартная ошибка")
    execution_time: float = Field(..., description="Время выполнения в секундах")
    memory_used: int = Field(..., description="Использованная память в МБ")
    cpu_used: float = Field(..., description="Использованный CPU в процентах")
    success: bool = Field(..., description="Успешность выполнения")


class TestsRequest(BaseModel):
    """Запрос на выполнение тестов"""
    lang: Language = Field(..., description="Язык программирования")
    code: str = Field(..., description="Код для тестирования")
    tests: List[TestCase] = Field(..., description="Список тестовых случаев")
    timeout: Optional[int] = Field(None, description="Таймаут выполнения в секундах")
    lang_version: Optional[str] = Field(None, description="Версия языка")
    environment: Optional[str] = Field(None, description="Виртуальное окружение")
    
    # Указываем Pytest, что это не тест
    __test__ = False
    
    @field_validator('tests')
    @classmethod
    def validate_tests(cls, v):
        if not v:
            raise ValueError('Должен быть указан хотя бы один тест')
        if len(v) > 100:
            raise ValueError('Слишком много тестов (максимум 100)')
        return v


class TestResult(BaseModel):
    """Результат выполнения теста"""
    id: int = Field(..., description="Идентификатор теста")
    stdout: str = Field(..., description="Стандартный вывод")
    stderr: str = Field(..., description="Стандартная ошибка")
    execution_time: float = Field(..., description="Время выполнения в секундах")
    success: bool = Field(..., description="Успешность выполнения")


class TestsResponse(BaseModel):
    """Ответ на выполнение тестов"""
    results: List[TestResult] = Field(..., description="Результаты тестов")
    total_time: float = Field(..., description="Общее время выполнения")


class StatusResponse(BaseModel):
    """Статус системы"""
    status: str = Field(..., description="Статус системы")
    workers: int = Field(..., description="Количество активных воркеров")
    queue_length: int = Field(..., description="Длина очереди задач")
    available_environments: List[str] = Field(..., description="Доступные окружения")


class ErrorResponse(BaseModel):
    """Ответ с ошибкой"""
    error: str = Field(..., description="Описание ошибки")
    details: Optional[str] = Field(None, description="Детали ошибки")
