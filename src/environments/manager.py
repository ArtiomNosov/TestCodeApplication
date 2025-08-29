import os
import subprocess
import venv
from pathlib import Path
from typing import Dict, Optional, List
from src.utils.config import config
from src.utils.logger import logger


class EnvironmentManager:
    """Управление Python виртуальными окружениями"""
    
    def __init__(self):
        self.requirements_dir = Path(config.requirements_dir)
        self.venv_dir = Path(config.venv_dir)
        self.venv_dir.mkdir(exist_ok=True)
        self._environments: Dict[str, Path] = {}
        self._load_environments()
    
    def _load_environments(self) -> None:
        """Загрузка доступных окружений из requirements директории"""
        if not self.requirements_dir.exists():
            logger.warning(f"Requirements directory {self.requirements_dir} not found")
            return
        
        for req_file in self.requirements_dir.glob("*.txt"):
            env_name = req_file.stem
            self._environments[env_name] = req_file
            logger.info(f"Loaded environment: {env_name}")
    
    def get_available_environments(self) -> List[str]:
        """Получение списка доступных окружений"""
        return list(self._environments.keys())
    
    def get_environment_path(self, environment: str) -> Optional[Path]:
        """Получение пути к файлу requirements для окружения"""
        return self._environments.get(environment)
    
    def create_venv(self, environment: str) -> Path:
        """Создание виртуального окружения для указанного environment"""
        if environment not in self._environments:
            raise ValueError(f"Environment '{environment}' not found")
        
        venv_path = self.venv_dir / environment
        
        if venv_path.exists():
            logger.info(f"Virtual environment {environment} already exists")
            return venv_path
        
        logger.info(f"Creating virtual environment for {environment}")
        
        # Создание venv
        venv.create(venv_path, with_pip=True)
        
        # Исправление прав доступа к исполняемым файлам
        try:
            subprocess.run([
                "chmod", "-R", "755", str(venv_path / "bin")
            ], check=True, capture_output=True, timeout=60)
            logger.info(f"Fixed permissions for {environment}")
        except subprocess.CalledProcessError as e:
            logger.warning(f"Failed to fix permissions for {environment}: {e}")
        
        # Установка зависимостей
        requirements_file = self._environments[environment]
        pip_path = venv_path / "bin" / "pip"
        
        try:
            subprocess.run([
                str(pip_path), "install", "-r", str(requirements_file)
            ], check=True, capture_output=True, timeout=300)
            logger.info(f"Virtual environment {environment} created successfully")
        except subprocess.TimeoutExpired:
            logger.error(f"Timeout while creating venv for {environment}")
            raise
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to create venv for {environment}: {e}")
            raise
        
        return venv_path
    
    def get_python_path(self, environment: str) -> Path:
        """Получение пути к Python интерпретатору выбранного окружения.

        Если виртуальное окружение ещё не создано, оно будет создано
        и в него будут установлены зависимости из соответствующего
        requirements-файла.
        """
        # Проверяем, что окружение объявлено
        if environment not in self._environments:
            raise ValueError(f"Environment '{environment}' not found")

        venv_path = self.venv_dir / environment

        # Создаем venv при первом обращении
        if not venv_path.exists():
            self.create_venv(environment)

        python_path = venv_path / "bin" / "python"
        if not python_path.exists():
            # Если по какой-то причине интерпретатор отсутствует – пересоздадим venv
            logger.warning(
                f"Python interpreter not found for environment {environment}, recreating venv"
            )
            # На случай частично сломанного окружения – пробуем пересоздать
            try:
                import shutil
                shutil.rmtree(venv_path)
            except Exception as e:
                logger.warning(f"Failed to remove broken venv {environment}: {e}")
            self.create_venv(environment)
            python_path = venv_path / "bin" / "python"

        logger.info(f"Using python interpreter for environment '{environment}': {python_path}")
        return python_path
    
    def cleanup_old_venvs(self, max_age_hours: int = 24) -> None:
        """Очистка старых виртуальных окружений"""
        import time
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        for venv_path in self.venv_dir.iterdir():
            if venv_path.is_dir():
                age = current_time - venv_path.stat().st_mtime
                if age > max_age_seconds:
                    try:
                        import shutil
                        shutil.rmtree(venv_path)
                        logger.info(f"Cleaned up old venv: {venv_path.name}")
                    except Exception as e:
                        logger.error(f"Failed to cleanup venv {venv_path.name}: {e}")


# Глобальный экземпляр менеджера окружений
env_manager = EnvironmentManager()
