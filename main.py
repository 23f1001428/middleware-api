from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid
import time

app = FastAPI()

EMAIL = "23f1001428@ds.study.iitm.ac.in"

ALLOWED_ORIGINS = [
    "https://app-pyfh3d.example.com",
]

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limit configuration
LIMIT = 12
WINDOW = 10  # seconds

clients = {}


@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):

    # --------------------
    # Request Context
    # --------------------
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    # --------------------
    # Rate Limiting
    # --------------------
    client = request.headers.get("X-Client-Id", "anonymous")

    now = time.time()

    timestamps = clients.get(client, [])

    timestamps = [t for t in timestamps if now - t < WINDOW]

    if len(timestamps) >= LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers={"X-Request-ID": request_id},
        )

    timestamps.append(now)

    clients[client] = timestamps

    response = await call_next(request)

    response.headers["X-Request-ID"] = request_id

    return response


@app.get("/ping")
def ping(request: Request):
    return {
        "email": EMAIL,
        "request_id": request.state.request_id,
    }