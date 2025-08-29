import asyncio
import time
from typing import List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from src.api.models import (
    ExecuteRequest, ExecuteResponse, TestsRequest, TestsResponse,
    StatusResponse, TestResult, Language
)
from src.core.executor import code_executor
from src.core.queue import worker_pool, TaskPriority
from src.environments.manager import env_manager
from src.utils.config import config
from src.utils.logger import logger


router = APIRouter()


@router.post("/execute", response_model=ExecuteResponse)
async def execute_code(request: ExecuteRequest) -> ExecuteResponse:
    """Выполнение кода"""
    try:
        logger.info(f"Starting execute_code with request: {request}")
        
        # Валидация языка
        if request.lang != Language.PYTHON:
            raise HTTPException(
                status_code=400,
                detail=f"Язык {request.lang} пока не поддерживается"
            )
        
        # Установка значений по умолчанию
        timeout = request.timeout or config.default_timeout
        environment = request.environment or config.default_environment
        
        # Проверка доступности окружения
        if environment not in env_manager.get_available_environments():
            raise HTTPException(
                status_code=400,
                detail=f"Окружение {environment} не найдено"
            )
        
        logger.info(f"Executing Python code with environment {environment}")
        
        # Выполнение кода
        try:
            result = code_executor.execute_python(
                code=request.code,
                timeout=timeout,
                environment=environment
            )
        except Exception as e:
            logger.error(f"Executor error: {e}")
            raise
        
        return ExecuteResponse(
            stdout=result.stdout,
            stderr=result.stderr,
            execution_time=result.execution_time,
            memory_used=result.memory_used,
            cpu_used=result.cpu_used,
            success=result.success
        )
        
    except ValueError as e:
        # Ошибки валидации (например, несуществующее окружение)
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error executing code: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tests", response_model=TestsResponse)
async def run_tests(request: TestsRequest) -> TestsResponse:
    """Выполнение тестов"""
    try:
        # Валидация языка
        if request.lang != Language.PYTHON:
            raise HTTPException(
                status_code=400,
                detail=f"Язык {request.lang} пока не поддерживается"
            )
        
        # Установка значений по умолчанию
        timeout = request.timeout or config.default_timeout
        environment = request.environment or config.default_environment
        
        # Проверка доступности окружения
        if environment not in env_manager.get_available_environments():
            raise HTTPException(
                status_code=400,
                detail=f"Окружение {environment} не найдено"
            )
        
        logger.info(f"Running {len(request.tests)} tests with environment {environment}")
        
        start_time = time.time()
        results: List[TestResult] = []
        
        # Параллельное выполнение тестов
        tasks = []
        for test in request.tests:
            task = asyncio.create_task(
                _execute_test(test, request.code, timeout, environment)
            )
            tasks.append(task)
        
        # Ожидание завершения всех тестов
        test_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Обработка результатов
        for i, result in enumerate(test_results):
            if isinstance(result, Exception):
                # Ошибка выполнения теста
                results.append(TestResult(
                    id=request.tests[i].id,
                    stdout="",
                    stderr=f"Test execution error: {str(result)}",
                    execution_time=0.0,
                    success=False
                ))
            else:
                results.append(result)
        
        total_time = time.time() - start_time
        
        return TestsResponse(
            results=results,
            total_time=total_time
        )
        
    except Exception as e:
        logger.error(f"Error running tests: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _execute_test(
    test: "TestCase",
    code: str,
    timeout: int,
    environment: str
) -> TestResult:
    """Выполнение одного теста"""
    start_time = time.time()
    
    try:
        # Добавление входных данных в код
        test_code = f"""
import sys
from io import StringIO

# Перенаправление stdin для теста
sys.stdin = StringIO('''{test.input}''')

{code}
"""
        
        # Выполнение кода
        result = code_executor.execute_python(
            code=test_code,
            timeout=timeout,
            environment=environment
        )
        
        execution_time = time.time() - start_time
        
        return TestResult(
            id=test.id,
            stdout=result.stdout,
            stderr=result.stderr,
            execution_time=execution_time,
            success=result.success
        )
        
    except Exception as e:
        execution_time = time.time() - start_time
        return TestResult(
            id=test.id,
            stdout="",
            stderr=f"Test execution error: {str(e)}",
            execution_time=execution_time,
            success=False
        )


@router.get("/status", response_model=StatusResponse)
async def get_status() -> StatusResponse:
    """Получение статуса системы"""
    try:
        worker_status = await worker_pool.get_status()
        available_envs = env_manager.get_available_environments()
        
        return StatusResponse(
            status="running",
            workers=worker_status['active_workers'],
            queue_length=worker_status['queue']['queue_length'],
            available_environments=available_envs
        )
        
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/environments")
async def get_environments() -> List[str]:
    """Получение списка доступных окружений"""
    try:
        return env_manager.get_available_environments()
    except Exception as e:
        logger.error(f"Error getting environments: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/health")
async def health_check() -> dict:
    """Проверка здоровья системы"""
    return {"status": "healthy", "timestamp": time.time()}
