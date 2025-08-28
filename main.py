import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from src.api.routes import router
from src.core.queue import worker_pool
from src.utils.logger import logger
from src.utils.config import config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Запуск приложения
    logger.info("Starting Test Code Application")
    logger.info(f"Configuration: {config}")
    
    # Запуск пула воркеров
    await worker_pool.start()
    logger.info("Worker pool started")
    
    yield
    
    # Остановка приложения
    logger.info("Stopping Test Code Application")
    await worker_pool.stop()
    logger.info("Worker pool stopped")


# Создание FastAPI приложения
app = FastAPI(
    title="Test Code Application",
    description="API для безопасного исполнения и тестирования кода на Python",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене ограничить конкретными доменами
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутов
app.include_router(router, prefix="/api/v1", tags=["code-execution"])


@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "Test Code Application API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "/api/v1/status"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Глобальный обработчик исключений"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "details": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level=config.log_level.lower()
    )
