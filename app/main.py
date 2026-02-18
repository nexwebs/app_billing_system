from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.core.config import settings
from app.infrastructure.database.connection import init_database, DatabaseConfig
from app.api.middleware import AuthMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting up FastAPI application...")

    # Initialize database
    try:
        await init_database(settings.DATABASE_URL)
        print("Database initialized successfully")
    except Exception as e:
        print(f"Database initialization failed: {e}")
        raise

    yield

    # Shutdown
    print("Shutting down FastAPI application...")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Server Billing System API",
    lifespan=lifespan,
)

# CORS middleware - permitir todos los orígenes durante desarrollo
origins = [
    "http://localhost:5173",
    "http://localhost:4321",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "*",  # Permitir todos durante desarrollo
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware de autenticación
app.add_middleware(AuthMiddleware)

# Static files for PDFs
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Server Billing System is running"}


@app.get("/")
async def root():
    return {
        "message": "Welcome to Server Billing System",
        "version": "1.0.0",
        "environment": settings.APP_ENV,
    }


# Database dependency
from app.infrastructure.database.connection import DatabaseConfig, get_session

# Create database configuration instance
db_config = DatabaseConfig(settings.DATABASE_URL)


async def get_db_session():
    async for session in get_session(db_config.SessionLocal):
        yield session


# Import and include routers
from app.api.routes import api_router

app.include_router(api_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.LOG_LEVEL.lower(),
    )
