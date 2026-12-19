from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, tasks, users

app = FastAPI(
    title="TaskHive API",
    version="0.1.0",
    description="Backend for TaskHive, a personal task manager. "
                "Authenticate with /auth/register, /auth/login or /auth/google, "
                "then send the returned token as `Authorization: Bearer <token>`.",
)

# The API authenticates with a Bearer token header (not cookies), so credentials are not needed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(tasks.router)


@app.get("/health", tags=["meta"], summary="Health check")
def health():
    return {"status": "ok"}


@app.get("/", tags=["meta"], summary="API root")
def root():
    return {"message": "TaskHive API is running", "docs": "/docs"}
