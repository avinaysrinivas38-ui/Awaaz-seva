import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv()
from . import db, extract  # noqa: E402  (after load_dotenv so DB_PATH is read)

db.DB_PATH = os.getenv("DB_PATH", "awaaz.db")
db.init()
app = FastAPI(title="Awaaz Seva")
STATIC = Path(__file__).resolve().parent.parent / "static"


class ExtractIn(BaseModel):
    transcript: str
    lang: str = "en-IN"


class ComplaintIn(BaseModel):
    category: str
    department: str
    location_text: str | None = None
    description: str | None = None
    duration: str | None = None
    urgency: str = "medium"
    lat: float | None = None
    lng: float | None = None
    language: str | None = None
    transcript: str | None = None


class StatusIn(BaseModel):
    status: str


class DetailsIn(BaseModel):
    text: str


def admin_only(x_admin_token: str = Header(default="")):
    if x_admin_token != os.getenv("ADMIN_TOKEN", "change-me"):
        raise HTTPException(401, "Invalid admin token")


@app.post("/api/extract")
def api_extract(body: ExtractIn):
    return extract.extract(body.transcript, body.lang)


@app.post("/api/complaints")
def api_create(body: ComplaintIn):
    return db.create(body.model_dump())


@app.get("/api/complaints/{tracking_id}")
def api_get(tracking_id: str):
    row = db.get(tracking_id.upper())
    if not row:
        raise HTTPException(404, "Complaint not found")
    return row


@app.post("/api/complaints/{tracking_id}/details")
def api_details(tracking_id: str, body: DetailsIn):
    if not db.get(tracking_id.upper()):
        raise HTTPException(404, "Complaint not found")
    return db.add_details(tracking_id.upper(), body.text)


@app.get("/api/admin/complaints", dependencies=[Depends(admin_only)])
def api_list():
    return db.list_all()


@app.patch("/api/admin/complaints/{tracking_id}", dependencies=[Depends(admin_only)])
def api_status(tracking_id: str, body: StatusIn):
    if body.status not in ("Received", "In progress", "Resolved"):
        raise HTTPException(400, "Bad status")
    return db.set_status(tracking_id.upper(), body.status)


@app.get("/admin")
def admin_page():
    return FileResponse(STATIC / "admin.html")


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
