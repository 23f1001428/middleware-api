from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
import time

app = FastAPI()

EMAIL = "23f1001428@ds.study.iitm.ac.in"

# Allowed CORS origins
ALLOWED_ORIGINS = [
    "https://app-pyfh3d.example.com",
    "https://exam.sanand.workers.dev",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# -----------------------------
# Rate Limiting Configuration
# -----------------------------
LIMIT = 12
WINDOW = 10  # seconds

clients = {}


@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):
    # Skip rate limiting for CORS preflight requests
    if request.method == "OPTIONS":
        return await call_next(request)

    # -----------------------------
    # Request Context Middleware
    # -----------------------------
    request_id = request.headers.get("X-Request-ID")
    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    # -----------------------------
    # Per-client Rate Limiting
    # -----------------------------
    client_id = request.headers.get("X-Client-Id", "anonymous")
    now = time.time()

    timestamps = clients.get(client_id, [])

    # Keep only timestamps within the last WINDOW seconds
    timestamps = [t for t in timestamps if now - t < WINDOW]

    if len(timestamps) >= LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={"X-Request-ID": request_id},
        )

    timestamps.append(now)
    clients[client_id] = timestamps

    response = await call_next(request)

    # Return request ID in response header
    response.headers["X-Request-ID"] = request_id

    return response


@app.get("/ping")
async def ping(request: Request):
    return {
        "email": EMAIL,
        "request_id": request.state.request_id,
    }