import pytest
import asyncio
import time
from src.core.queue import TaskQueue, WorkerPool, TaskPriority, Task


class TestTaskQueue:
    """Тесты для TaskQueue"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.queue = TaskQueue()
    
    @pytest.mark.asyncio
    async def test_add_task(self):
        """Тест добавления задачи в очередь"""
        task_id = await self.queue.add_task(
            TaskPriority.NORMAL,
            {"code": "print('test')"},
            lambda x: x
        )
        
        assert task_id.startswith("task_")
        status = await self.queue.get_queue_status()
        assert status['queue_length'] == 1
    
    @pytest.mark.asyncio
    async def test_task_priority_ordering(self):
        """Тест упорядочивания задач по приоритету"""
        # Добавляем задачи с разными приоритетами
        await self.queue.add_task(TaskPriority.LOW, {"id": "low"})
        await self.queue.add_task(TaskPriority.HIGH, {"id": "high"})
        await self.queue.add_task(TaskPriority.NORMAL, {"id": "normal"})
        await self.queue.add_task(TaskPriority.URGENT, {"id": "urgent"})
        
        # Проверяем порядок извлечения (по убыванию приоритета)
        task1 = await self.queue.get_next_task()
        assert task1.data["id"] == "urgent"
        
        task2 = await self.queue.get_next_task()
        assert task2.data["id"] == "high"
        
        task3 = await self.queue.get_next_task()
        assert task3.data["id"] == "normal"
        
        task4 = await self.queue.get_next_task()
        assert task4.data["id"] == "low"
    
    @pytest.mark.asyncio
    async def test_get_next_task_empty_queue(self):
        """Тест получения задачи из пустой очереди"""
        task = await self.queue.get_next_task()
        assert task is None
    
    @pytest.mark.asyncio
    async def test_queue_status(self):
        """Тест получения статуса очереди"""
        # Добавляем несколько задач
        await self.queue.add_task(TaskPriority.NORMAL, {"id": "1"})
        await self.queue.add_task(TaskPriority.HIGH, {"id": "2"})
        
        status = await self.queue.get_queue_status()
        
        assert status['queue_length'] == 2
        assert len(status['pending_tasks']) == 2
        assert status['pending_tasks'][0]['priority'] == 'HIGH'
        assert status['pending_tasks'][1]['priority'] == 'NORMAL'


class TestWorkerPool:
    """Тесты для WorkerPool"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        self.worker_pool = WorkerPool(max_workers=2)
    
    def teardown_method(self):
        """Очистка после каждого теста"""
        # Останавливаем пул воркеров если он запущен
        if self.worker_pool._running:
            asyncio.run(self.worker_pool.stop())
    
    @pytest.mark.asyncio
    async def test_start_worker_pool(self):
        """Тест запуска пула воркеров"""
        await self.worker_pool.start()
        
        assert self.worker_pool._running is True
        assert len(self.worker_pool._workers) == 2
        
        # Останавливаем пул
        await self.worker_pool.stop()
    
    @pytest.mark.asyncio
    async def test_stop_worker_pool(self):
        """Тест остановки пула воркеров"""
        await self.worker_pool.start()
        await self.worker_pool.stop()
        
        assert self.worker_pool._running is False
        assert len(self.worker_pool._workers) == 0
    
    @pytest.mark.asyncio
    async def test_submit_task(self):
        """Тест отправки задачи в пул"""
        await self.worker_pool.start()
        
        task_id = await self.worker_pool.submit_task(
            TaskPriority.NORMAL,
            {"data": "test"}
        )
        
        assert task_id.startswith("task_")
        
        # Проверяем, что задача добавлена в очередь
        status = await self.worker_pool.get_status()
        assert status['queue']['queue_length'] == 1
        
        await self.worker_pool.stop()
    
    @pytest.mark.asyncio
    async def test_worker_processing(self):
        """Тест обработки задач воркерами"""
        await self.worker_pool.start()
        
        # Создаем простую задачу с callback
        async def simple_task(data):
            await asyncio.sleep(0.1)
            return {"processed": data["input"]}
        
        # Отправляем задачу
        task_id = await self.worker_pool.submit_task(
            TaskPriority.NORMAL,
            {"input": "test_data"},
            simple_task
        )
        
        # Ждем немного для обработки
        await asyncio.sleep(0.5)
        
        # Проверяем статус
        status = await self.worker_pool.get_status()
        assert status['queue']['queue_length'] == 0
        
        await self.worker_pool.stop()
    
    @pytest.mark.asyncio
    async def test_worker_pool_status(self):
        """Тест получения статуса пула воркеров"""
        await self.worker_pool.start()
        
        status = await self.worker_pool.get_status()
        
        assert status['max_workers'] == 2
        assert status['active_workers'] == 0
        assert status['running'] is True
        assert 'queue' in status
        
        await self.worker_pool.stop()
    
    @pytest.mark.asyncio
    async def test_multiple_workers(self):
        """Тест работы нескольких воркеров"""
        await self.worker_pool.start()
        
        # Создаем несколько задач
        async def slow_task(data):
            await asyncio.sleep(0.2)
            return {"task_id": data["id"]}
        
        # Отправляем несколько задач
        task_ids = []
        for i in range(3):
            task_id = await self.worker_pool.submit_task(
                TaskPriority.NORMAL,
                {"id": i},
                slow_task
            )
            task_ids.append(task_id)
        
        # Ждем обработки
        await asyncio.sleep(0.5)
        
        # Проверяем, что задачи обработаны
        status = await self.worker_pool.get_status()
        assert status['queue']['queue_length'] == 0
        
        await self.worker_pool.stop()


class TestTask:
    """Тесты для модели Task"""
    
    def test_task_creation(self):
        """Тест создания задачи"""
        task = Task(
            id="test_task",
            priority=TaskPriority.HIGH,
            data={"code": "print('test')"}
        )
        
        assert task.id == "test_task"
        assert task.priority == TaskPriority.HIGH
        assert task.data["code"] == "print('test')"
        assert task.created_at > 0
        assert task.completed is False
        assert task.result is None
        assert task.error is None
    
    def test_task_with_callback(self):
        """Тест создания задачи с callback"""
        def test_callback(data):
            return data["input"] * 2
        
        task = Task(
            id="callback_task",
            priority=TaskPriority.NORMAL,
            data={"input": 5},
            callback=test_callback
        )
        
        assert task.callback is not None
        assert task.callback({"input": 5}) == 10


class TestTaskPriority:
    """Тесты для приоритетов задач"""
    
    def test_priority_values(self):
        """Тест значений приоритетов"""
        assert TaskPriority.LOW.value == 1
        assert TaskPriority.NORMAL.value == 2
        assert TaskPriority.HIGH.value == 3
        assert TaskPriority.URGENT.value == 4
    
    def test_priority_comparison(self):
        """Тест сравнения приоритетов"""
        assert TaskPriority.URGENT > TaskPriority.HIGH
        assert TaskPriority.HIGH > TaskPriority.NORMAL
        assert TaskPriority.NORMAL > TaskPriority.LOW
        assert TaskPriority.LOW < TaskPriority.URGENT
