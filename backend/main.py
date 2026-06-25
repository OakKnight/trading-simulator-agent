from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, trading, account, admin, chat, market
from app.scheduler import start_scheduler, shutdown_scheduler
from app.routers import documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title="Trading Simulator API",
    description="A trading simulator backend API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(trading.router)
app.include_router(account.router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(market.router)
app.include_router(documents.router)


@app.get("/")
def root():
    return {"message": "Trading Simulator API", "version": "1.0.0"}


@app.get("/health")
def health_check():
   return {"status": "healthy"}

