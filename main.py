import logging
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from contextlib import asynccontextmanager

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from models.database import init_db
from services.scheduler import start_scheduler
from routes import validator, radar, admin

# --- Production Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("BeitWatanVIP")

# --- Rate Limiting Setup ---
limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Database...")
    init_db()
    logger.info("Starting Radar Scheduler...")
    start_scheduler()
    yield
    logger.info("Shutting down...")

app = FastAPI(
    title="بيت الوطن VIP Radar",
    description="بوابة الطمأنينة للمصريين في الخارج - نظام المراقبة العالمي",
    version="3.0.0",
    lifespan=lifespan
)

# Rate limiter configuration
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Include Routers
app.include_router(validator.router)
app.include_router(radar.router)
app.include_router(admin.router)

@app.get("/", response_class=HTMLResponse)
@limiter.limit("20/minute")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# --- Custom Global Error Handlers ---
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return templates.TemplateResponse("index.html", {"request": request, "error": "الصفحة غير موجودة"}, status_code=404)

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    logger.error(f"Internal Server Error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"message": "حدث خطأ داخلي في الخادم. يرجى المحاولة لاحقاً."}
    )

if __name__ == "__main__":
    import uvicorn
    logger.info("Beit Watan VIP Radar is taking off! 🚀")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
