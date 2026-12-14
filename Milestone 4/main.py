import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from person_2_workflow.input import Ticket
from person_2_workflow.repository import Store
from person_2_workflow.service import Service

ROOT = Path(__file__).resolve().parent


class Feedback(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rating: int = Field(ge=1, le=5)
    solved: bool
    comment: str = Field(default="", max_length=1000)


class Resolution(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    solution: str = Field(min_length=5, max_length=2500)


def make_app(path, engine=None):
    store = Store(path)

    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = engine or Service()
        yield

    api = FastAPI(title="SupportPilot | Milestone 4", lifespan=lifespan)

    @api.get("/")
    def dashboard():
        return FileResponse(ROOT / "person_1_dashboard/index.html")

    @api.get("/api/v1/dashboard")
    def analytics(status:str="", q:str="", offset:int=Query(0, ge=0)):
        rows = store.queue(status, q.strip(), offset)
        return {**store.summary(), "tickets":rows[:20], "more":len(rows)>20,
                "cache":api.state.engine.search.stats(), "mode":api.state.engine.mode}

    @api.post("/api/v1/tickets", status_code=201)
    def submit(ticket:Ticket):
        return store.get(store.save(api.state.engine.process(ticket)))

    @api.get("/api/v1/tickets/{key}")
    def detail(key:str):
        try:
            return store.get(key)
        except KeyError:
            raise HTTPException(404,"Unknown ticket")

    @api.post("/api/v1/tickets/{key}/resolve")
    def complete(key:str, data:Resolution):
        detail(key)
        try:
            store.complete(key,data.solution)
        except ValueError as exc:
            raise HTTPException(409,str(exc))
        return detail(key)

    @api.post("/api/v1/tickets/{key}/feedback")
    def feedback(key:str, data:Feedback):
        detail(key)
        try:
            store.rate(key, **data.model_dump())
        except ValueError as exc:
            raise HTTPException(409,str(exc))
        return detail(key)

    return api


def create_app():
    return make_app(os.getenv("M4_DATABASE", str(ROOT / "milestone4.sqlite3")))
