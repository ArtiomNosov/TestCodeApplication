import logging
import sys
from typing import Any, Dict
from src.utils.config import config


def setup_logger() -> logging.Logger:
    """Настройка структурированного логгера"""
    logger = logging.getLogger("test_code_app")
    logger.setLevel(getattr(logging, config.log_level.upper()))
    
    # Форматтер для структурированных логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Хендлер для консоли
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger


def log_execution_metrics(
    logger: logging.Logger,
    execution_time: float,
    memory_used: int,
    cpu_used: float,
    success: bool,
    error_type: str = None
) -> None:
    """Логирование метрик выполнения кода"""
    metrics = {
        "execution_time": execution_time,
        "memory_used_mb": memory_used,
        "cpu_used_percent": cpu_used,
        "success": success,
        "error_type": error_type
    }
    
    if success:
        logger.info(f"Code execution completed successfully: {metrics}")
    else:
        logger.warning(f"Code execution failed: {metrics}")


def log_security_event(
    logger: logging.Logger,
    event_type: str,
    details: Dict[str, Any]
) -> None:
    """Логирование событий безопасности"""
    logger.warning(f"Security event: {event_type} - {details}")


# Глобальный логгер
logger = setup_logger()
