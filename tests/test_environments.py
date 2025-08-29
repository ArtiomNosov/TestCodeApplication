import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.environments.manager import EnvironmentManager


class TestEnvironmentManager:
    """Тесты для EnvironmentManager"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        # Создание временной директории для тестов
        self.temp_dir = tempfile.mkdtemp()
        self.requirements_dir = Path(self.temp_dir) / "requirements"
        self.requirements_dir.mkdir()
        
        # Создание тестовых файлов requirements
        (self.requirements_dir / "default.txt").write_text("numpy==1.24.3\n")
        (self.requirements_dir / "py39.txt").write_text("numpy==1.21.6\n")
        
        # Мок для venv директории
        self.venv_dir = Path(self.temp_dir) / "venvs"
        self.venv_dir.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста"""
        shutil.rmtree(self.temp_dir)
    
    @patch('src.environments.manager.Path')
    def test_load_environments(self, mock_path):
        """Тест загрузки доступных окружений"""
        # Мок для requirements директории
        mock_path.return_value = self.requirements_dir
        
        manager = EnvironmentManager()
        environments = manager.get_available_environments()
        
        assert "default" in environments
        assert "py39" in environments
        assert len(environments) == 2
    
    @patch('src.environments.manager.Path')
    def test_get_environment_path(self, mock_path):
        """Тест получения пути к файлу requirements"""
        mock_path.return_value = self.requirements_dir
        
        manager = EnvironmentManager()
        path = manager.get_environment_path("default")
        
        assert path is not None
        assert path.name == "default.txt"
    
    @patch('src.environments.manager.Path')
    def test_get_environment_path_not_found(self, mock_path):
        """Тест получения пути к несуществующему окружению"""
        mock_path.return_value = self.requirements_dir
        
        manager = EnvironmentManager()
        path = manager.get_environment_path("nonexistent")
        
        assert path is None
    
    @patch('src.environments.manager.Path')
    @patch('src.environments.manager.venv.create')
    @patch('subprocess.run')
    def test_create_venv_success(self, mock_run, mock_venv_create, mock_path):
        """Тест успешного создания виртуального окружения"""
        # Мокаем requirements директорию
        mock_req_dir = MagicMock()
        mock_req_dir.exists.return_value = True
        mock_req_dir.glob.return_value = [MagicMock(stem="default")]
        
        # Мокаем venv директорию
        mock_venv_dir = MagicMock()
        mock_venv_dir.mkdir.return_value = None
        
        # Мокаем путь к venv
        mock_venv_path = MagicMock()
        mock_venv_path.exists.return_value = False
        
        # Настраиваем моки
        mock_path.side_effect = [mock_req_dir, mock_venv_dir, mock_venv_path]
        
        # Мок для pip
        mock_pip_path = MagicMock()
        mock_venv_path.__truediv__.return_value.__truediv__.return_value = mock_pip_path
        
        # Мок для subprocess.run
        mock_run.return_value.returncode = 0
        
        manager = EnvironmentManager()
        result = manager.create_venv("default")
        
        # Проверяем, что результат не None
        assert result is not None
    
    @patch('src.environments.manager.Path')
    def test_create_venv_already_exists(self, mock_path):
        """Тест создания venv, который уже существует"""
        # Мокаем requirements директорию
        mock_req_dir = MagicMock()
        mock_req_dir.exists.return_value = True
        mock_req_dir.glob.return_value = [MagicMock(stem="default")]
        
        # Мокаем venv директорию
        mock_venv_dir = MagicMock()
        mock_venv_dir.mkdir.return_value = None
        
        # Мокаем путь к venv
        mock_venv_path = MagicMock()
        mock_venv_path.exists.return_value = True
        
        # Настраиваем моки
        mock_path.side_effect = [mock_req_dir, mock_venv_dir, mock_venv_path]
        
        manager = EnvironmentManager()
        result = manager.create_venv("default")
        
        # Проверяем, что результат не None
        assert result is not None
    
    @patch('src.environments.manager.Path')
    def test_create_venv_not_found(self, mock_path):
        """Тест создания venv для несуществующего окружения"""
        mock_path.return_value = self.requirements_dir
        
        manager = EnvironmentManager()
        
        with pytest.raises(ValueError, match="Environment 'nonexistent' not found"):
            manager.create_venv("nonexistent")
    
    def test_get_python_path(self):
        """Тест получения пути к Python интерпретатору"""
        # Создаем менеджер без моков
        manager = EnvironmentManager()
        result = manager.get_python_path("default")
        
        # Проверяем, что результат не None и является Path
        assert result is not None
        assert str(result) == "/usr/bin/python3"


class TestEnvironmentManagerIntegration:
    """Интеграционные тесты для EnvironmentManager"""
    
    def test_real_requirements_directory(self):
        """Тест с реальной директорией requirements"""
        # Проверяем, что приложение может загрузить реальные окружения
        from src.environments.manager import env_manager
        
        environments = env_manager.get_available_environments()
        assert len(environments) > 0
        
        # Проверяем наличие базовых окружений
        assert "default" in environments
        assert "py311" in environments
