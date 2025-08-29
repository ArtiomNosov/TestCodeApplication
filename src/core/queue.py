import asyncio
import time
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
from src.utils.config import config
from src.utils.logger import logger


class TaskPriority(Enum):
    """Приоритеты задач"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    
    def __lt__(self, other):
        if self.__class__ is other.__class__:
            return self.value < other.value
        return NotImplemented
    
    def __le__(self, other):
        if self.__class__ is other.__class__:
            return self.value <= other.value
        return NotImplemented
    
    def __gt__(self, other):
        if self.__class__ is other.__class__:
            return self.value > other.value
        return NotImplemented
    
    def __ge__(self, other):
        if self.__class__ is other.__class__:
            return self.value >= other.value
        return NotImplemented


@dataclass
class Task:
    """Задача для выполнения"""
    id: str
    priority: TaskPriority
    created_at: float = field(default_factory=time.time)
    data: Dict[str, Any] = field(default_factory=dict)
    callback: Optional[Callable] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    completed: bool = False


class TaskQueue:
    """Очередь задач с приоритизацией"""
    
    def __init__(self):
        self._queue: List[Task] = []
        self._lock = asyncio.Lock()
        self._task_counter = 0
    
    async def add_task(
        self,
        priority: TaskPriority,
        data: Dict[str, Any],
        callback: Optional[Callable] = None
    ) -> str:
        """Добавление задачи в очередь"""
        async with self._lock:
            task_id = f"task_{self._task_counter}"
            self._task_counter += 1
            
            task = Task(
                id=task_id,
                priority=priority,
                data=data,
                callback=callback
            )
            
            # Вставка с учетом приоритета
            self._insert_priority(task)
            logger.info(f"Added task {task_id} with priority {priority.name}")
            
            return task_id
    
    def _insert_priority(self, task: Task) -> None:
        """Вставка задачи с учетом приоритета"""
        # Вставляем задачи с высоким приоритетом в начало
        for i, existing_task in enumerate(self._queue):
            if task.priority.value > existing_task.priority.value:
                self._queue.insert(i, task)
                return
        
        # Если задача с низким приоритетом, добавляем в конец
        self._queue.append(task)
    
    async def get_next_task(self) -> Optional[Task]:
        """Получение следующей задачи из очереди"""
        async with self._lock:
            if self._queue:
                return self._queue.pop(0)
            return None
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Получение статуса очереди"""
        async with self._lock:
            return {
                'queue_length': len(self._queue),
                'pending_tasks': [
                    {
                        'id': task.id,
                        'priority': task.priority.name,
                        'created_at': task.created_at
                    }
                    for task in self._queue
                ]
            }


class WorkerPool:
    """Пул воркеров для параллельной обработки задач"""
    
    def __init__(self, max_workers: int):
        self.max_workers = max_workers
        self.active_workers = 0
        self.task_queue = TaskQueue()
        self._workers: List[asyncio.Task] = []
        self._running = False
    
    async def start(self) -> None:
        """Запуск пула воркеров"""
        if self._running:
            return
        
        self._running = True
        logger.info(f"Starting worker pool with {self.max_workers} workers")
        
        # Создание воркеров
        for i in range(self.max_workers):
            worker = asyncio.create_task(self._worker_loop(f"worker_{i}"))
            self._workers.append(worker)
    
    async def stop(self) -> None:
        """Остановка пула воркеров"""
        if not self._running:
            return
        
        self._running = False
        logger.info("Stopping worker pool")
        
        # Отмена всех воркеров
        for worker in self._workers:
            worker.cancel()
        
        # Ожидание завершения
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()
    
    async def submit_task(
        self,
        priority: TaskPriority,
        data: Dict[str, Any],
        callback: Optional[Callable] = None
    ) -> str:
        """Отправка задачи в очередь"""
        return await self.task_queue.add_task(priority, data, callback)
    
    async def _worker_loop(self, worker_name: str) -> None:
        """Основной цикл воркера"""
        logger.info(f"Worker {worker_name} started")
        
        while self._running:
            try:
                # Получение задачи из очереди
                task = await self.task_queue.get_next_task()
                if not task:
                    await asyncio.sleep(0.1)
                    continue
                
                self.active_workers += 1
                logger.info(f"Worker {worker_name} processing task {task.id}")
                
                try:
                    # Выполнение задачи
                    if task.callback:
                        task.result = await task.callback(task.data)
                    else:
                        # Заглушка для выполнения кода
                        task.result = await self._execute_code_task(task.data)
                    
                    task.completed = True
                    logger.info(f"Worker {worker_name} completed task {task.id}")
                    
                except Exception as e:
                    task.error = str(e)
                    task.completed = False
                    logger.error(f"Worker {worker_name} failed task {task.id}: {e}")
                
                finally:
                    self.active_workers -= 1
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker {worker_name} error: {e}")
                await asyncio.sleep(1)
        
        logger.info(f"Worker {worker_name} stopped")
    
    async def _execute_code_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Заглушка для выполнения задачи с кодом"""
        # Здесь будет интеграция с CodeExecutor
        await asyncio.sleep(0.1)  # Имитация выполнения
        return {"status": "executed", "data": data}
    
    async def get_status(self) -> Dict[str, Any]:
        """Получение статуса пула воркеров"""
        queue_status = await self.task_queue.get_queue_status()
        return {
            'max_workers': self.max_workers,
            'active_workers': self.active_workers,
            'running': self._running,
            'queue': queue_status
        }


# Глобальный экземпляр пула воркеров
worker_pool = WorkerPool(config.max_workers)
