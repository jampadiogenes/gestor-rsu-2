from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Trip, Alert, Driver, StatusEnum
from sqlalchemy import func

router = APIRouter()

@router.get("/dashboard/summary")
def get_summary(db: Session = Depends(get_db)):
    total_trips = db.query(Trip).count()
    open_trips = db.query(Trip).filter(Trip.status == StatusEnum.OPEN).count()
    closed_trips = db.query(Trip).filter(Trip.status == StatusEnum.CLOSED).count()
    total_distance = db.query(func.sum(Trip.total_distance)).scalar() or 0
    total_alerts_open = db.query(Alert).filter(Alert.resolved == False).count()
    total_weight = 0  # not implemented

    # Ranking de motoristas por número de viagens
    ranking = db.query(Driver.name, func.count(Trip.id).label("trips")).join(Trip).group_by(Driver.id).order_by(func.count(Trip.id).desc()).all()
    driver_ranking = [{"name": r[0], "trips": r[1]} for r in ranking]

    return {
        "total_trips": total_trips,
        "open_trips": open_trips,
        "closed_trips": closed_trips,
        "total_weight": total_weight,
        "total_distance": total_distance,
        "total_alerts_open": total_alerts_open,
        "driver_ranking": driver_ranking
    }