from fastapi import FastAPI
from app.routers import horses
app = FastAPI(title="Racing Service")
app.include_router(horses.router)



@app.get("/")
def home() -> dict:
    return {"message": "Welcome to Racing Service API"}

@app.get("/health")
def health() -> dict:
    return {"message": "Racing Service API is healthy"}