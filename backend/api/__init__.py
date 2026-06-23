# backend/api/__init__.py
from fastapi import APIRouter
from .routes import transcribe, summarize, meetings

api_router = APIRouter()
api_router.include_router(transcribe.router)
api_router.include_router(summarize.router)
api_router.include_router(meetings.router)