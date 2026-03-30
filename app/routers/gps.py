from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.services.gps_service import process_gps_point
from app.schemas import GpsPointCreate

router = APIRouter()

@router.post("/gps")
def receive_gps(gps: GpsPointCreate, db: Session = Depends(get_db)):
    return process_gps_point(db, gps)