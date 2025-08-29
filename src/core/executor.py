import os
import subprocess
import tempfile
import time
import signal
import psutil
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from src.utils.config import config
from src.utils.logger import logger
from src.environments.manager import env_manager


@dataclass
class ExecutionResult:
    """Результат выполнения кода"""
    stdout: str
    stderr: str
    execution_time: float
    memory_used: int
    cpu_used: float
    success: bool
    error_type: Optional[str] = None


class CodeExecutor:
    """Безопасное выполнение кода с изоляцией"""
    
    def __init__(self):
        self.temp_dir = Path(config.temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
    
    def execute_python(
        self,
        code: str,
        timeout: int,
        environment: str = "default",
        input_data: Optional[str] = None
    ) -> ExecutionResult:
        """Выполнение Python кода в безопасном окружении"""
        start_time = time.time()
        
        # Создание временного файла для кода
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.py',
            dir=self.temp_dir,
            delete=False
        ) as temp_file:
            temp_file.write(code)
            temp_file_path = temp_file.name
        
        try:
            # Получение Python интерпретатора из venv
            python_path = env_manager.get_python_path(environment)
            
            # Подготовка команды выполнения
            cmd = [str(python_path), temp_file_path]
            
            # Выполнение с ограничениями
            result = self._execute_with_limits(cmd, timeout, input_data)
            
            execution_time = time.time() - start_time
            
            # Логирование метрик
            from src.utils.logger import log_execution_metrics
            log_execution_metrics(
                logger,
                execution_time,
                result.get('memory_used', 0),
                result.get('cpu_used', 0),
                result.get('success', False),
                str(result.get('error_type') or "")
            )
            
            return ExecutionResult(
                stdout=result.get('stdout', ''),
                stderr=result.get('stderr', ''),
                execution_time=execution_time,
                memory_used=result.get('memory_used', 0),
                cpu_used=result.get('cpu_used', 0),
                success=result.get('success', False),
                error_type=result.get('error_type')
            )
            
        finally:
            # Очистка временного файла
            try:
                os.unlink(temp_file_path)
            except OSError:
                pass
    
    def _execute_with_limits(
        self,
        cmd: list,
        timeout: int,
        input_data: Optional[str] = None
    ) -> Dict[str, Any]:
        """Выполнение команды с ограничениями ресурсов"""
        try:
            # Запуск процесса с ограничениями
            # Ограничим количество потоков для численных библиотек,
            # чтобы избежать ошибок и чрезмерного распараллеливания
            safe_env = dict(os.environ)
            safe_env.setdefault("OMP_NUM_THREADS", "1")
            safe_env.setdefault("OPENBLAS_NUM_THREADS", "1")
            safe_env.setdefault("MKL_NUM_THREADS", "1")
            safe_env.setdefault("NUMEXPR_NUM_THREADS", "1")

            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE if input_data else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                preexec_fn=self._set_process_limits,
                env=safe_env
            )
            
            # Отправка входных данных если есть
            if input_data:
                stdout, stderr = process.communicate(
                    input_data, timeout=timeout
                )
            else:
                stdout, stderr = process.communicate(timeout=timeout)
            
            # Получение метрик процесса
            memory_used = self._get_process_memory(process.pid)
            cpu_used = self._get_process_cpu(process.pid)
            
            return {
                'stdout': stdout,
                'stderr': stderr,
                'success': process.returncode == 0,
                'memory_used': memory_used,
                'cpu_used': cpu_used,
                'error_type': None
            }
            
        except subprocess.TimeoutExpired:
            # Завершение процесса по таймауту
            process.kill()
            process.wait()
            return {
                'stdout': '',
                'stderr': f'Execution timeout after {timeout} seconds',
                'success': False,
                'memory_used': 0,
                'cpu_used': 0,
                'error_type': 'timeout'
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
    
    def _set_process_limits(self) -> None:
        """Установка ограничений для дочернего процесса"""
        try:
            import resource
            
            # Ограничение CPU времени
            resource.setrlimit(resource.RLIMIT_CPU, (config.max_execution_time, config.max_execution_time))
            
            # Ограничение памяти
            memory_limit = config.max_memory_mb * 1024 * 1024  # в байтах
            resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
            
            # Ограничение количества файлов (оставим запас для C-расширений)
            resource.setrlimit(resource.RLIMIT_NOFILE, (1024, 1024))
            
            # Отключение создания core файлов
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            
        except Exception as e:
            logger.warning(f"Failed to set process limits: {e}")
    
    def _get_process_memory(self, pid: int) -> int:
        """Получение использованной памяти процесса в МБ"""
        try:
            process = psutil.Process(pid)
            memory_info = process.memory_info()
            return memory_info.rss // (1024 * 1024)  # в МБ
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return 0
    
    def _get_process_cpu(self, pid: int) -> float:
        """Получение использованного CPU процесса в процентах"""
        try:
            process = psutil.Process(pid)
            cpu_percent = process.cpu_percent()
            return min(cpu_percent, config.max_cpu_percent)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return 0.0


# Глобальный экземпляр исполнителя кода
code_executor = CodeExecutor()
