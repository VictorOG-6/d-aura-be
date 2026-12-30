import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from routers import auth, cart, dashboard, image, order, payment, product, review, user
from services.image_service import image_service


def get_cors_origins() -> list[str]:
    origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

  def add_origin(value: str | None) -> None:
        if not value:
            return
        normalized = value.strip().rstrip("/")
        if normalized and normalized not in origins:
            origins.append(normalized)

    add_origin(os.getenv("FRONTEND_URL"))
    for part in os.getenv("CORS_ORIGINS", "").split(","):
        add_origin(part)

    return origins


app = FastAPI()

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET_KEY"),
    session_cookie="session",
    max_age=3600,
    same_site="lax",
    https_only=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://daura-drab.vercel.app",
    ],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/uploads", StaticFiles(directory=image_service.UPLOAD_ROOT), name="uploads")

app.include_router(auth.router)
app.include_router(user.router)
app.include_router(product.router)
app.include_router(image.router)
app.include_router(cart.router)
app.include_router(order.router)
app.include_router(payment.router)
app.include_router(review.router)
app.include_router(dashboard.router)