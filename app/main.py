from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers from the routes module
# Ensure 'app.routes.departments' exists and has a 'router' object.
from app.routes import departments


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for the FastAPI application.
    Replaces the deprecated @app.on_event("startup") and "shutdown".

    Use this to initialize resources that should live as long as the app:
    - Database connection pools (if not lazy-loaded)
    - Redis clients
    - ML models
    """
    # Startup logic:
    # e.g., logger.info("Application starting up...")
    print("Startup: Application is initializing...")

    yield  # The application runs here

    # Shutdown logic:
    # e.g., await redis.close()
    print("Shutdown: Cleaning up resources...")


# Initialize the application with metadata for Swagger UI
app = FastAPI(
    title="Department API",
    description="Hierarchy Management System with strict validation and recursive structures.",
    version="0.1.0",
    lifespan=lifespan,
    # docs_url="/docs",  # You can hide docs in production by setting this to None
    # redoc_url="/redoc",
)

# --- Middleware Configuration ---
# Allow requests from any origin (simplify development).
# In production, specify exact domains (e.g., ["https://my-frontend.com"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Router Registration ---
# We include the departments router.
# Best Practice: Keep the main file clean and delegate logic to routers.
app.include_router(departments.router, prefix="/departments", tags=["Departments"])


@app.get("/", tags=["Health"])
async def root():
    """
    Health check endpoint.
    Used by Docker/Kubernetes to verify the container is running.
    """
    return {
        "message": "Department API is running",
        "docs": "/docs",
        "redoc": "/redoc"
    }