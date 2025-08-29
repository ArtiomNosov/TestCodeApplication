import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class Config:
    """Конфигурация приложения через переменные окружения"""
    
    # Основные настройки
    max_workers: int = int(os.getenv("MAX_WORKERS", "4"))
    default_timeout: int = int(os.getenv("DEFAULT_TIMEOUT", "10"))
    default_lang_version: str = os.getenv("DEFAULT_LANG_VERSION", "3.11")
    default_environment: str = os.getenv("DEFAULT_ENVIRONMENT", "default")
    
    # Безопасность
    max_cpu_percent: int = int(os.getenv("MAX_CPU_PERCENT", "50"))
    max_memory_mb: int = int(os.getenv("MAX_MEMORY_MB", "512"))
    max_execution_time: int = int(os.getenv("MAX_EXECUTION_TIME", "30"))
    enable_network: bool = os.getenv("ENABLE_NETWORK", "false").lower() == "true"
    
    # Пути
    requirements_dir: str = os.getenv("REQUIREMENTS_DIR", "requirements")
    temp_dir: str = os.getenv("TEMP_DIR", "/tmp/code_execution")
    venv_dir: str = os.getenv("VENV_DIR", "/app/venvs")
    
    # Логирование
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    def __post_init__(self):
        """Валидация конфигурации"""
        if self.max_workers < 1:
            raise ValueError("MAX_WORKERS должен быть больше 0")
        if self.default_timeout < 1:
            raise ValueError("DEFAULT_TIMEOUT должен быть больше 0")
        if self.max_cpu_percent < 1 or self.max_cpu_percent > 100:
            raise ValueError("MAX_CPU_PERCENT должен быть от 1 до 100")
        if self.max_memory_mb < 64:
            raise ValueError("MAX_MEMORY_MB должен быть не менее 64")


# Глобальный экземпляр конфигурации
config = Config()
