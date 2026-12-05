from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from .database import initialize,get_engine
from .models_db import seed_stakeholders
from sqlalchemy.orm import Session
from .routes import pages,predictions,analytics

ROOT=Path(__file__).resolve().parents[1]
@asynccontextmanager
async def lifespan(app:FastAPI):
    initialize()
    with Session(get_engine()) as s:seed_stakeholders(s)
    yield

app=FastAPI(title='Smart Mobility Fleet Management',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
app.state.templates=Jinja2Templates(directory=ROOT/'templates')
app.include_router(pages.router)
app.include_router(predictions.router)
app.include_router(analytics.router)

@app.exception_handler(HTTPException)
async def http_error(request:Request,exc:HTTPException):
    if request.url.path.startswith('/api/'):
        return JSONResponse({'detail':exc.detail},status_code=exc.status_code)
    return app.state.templates.TemplateResponse(request,'error.html',{'message':exc.detail,'status_code':exc.status_code},status_code=exc.status_code)
