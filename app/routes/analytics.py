from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session
from sqlalchemy import func,select
from ..database import get_session
from ..models_db import BikeDataset,Prediction
from ..ml_service import get_thresholds
router=APIRouter(prefix='/api')
@router.get('/analytics')
def analytics(db:Session=Depends(get_session)):
    return {'historical_rows':db.scalar(select(func.count()).select_from(BikeDataset)),'historical_hourly_average':db.scalar(select(func.avg(BikeDataset.cnt))),'predictions_saved':db.scalar(select(func.count()).select_from(Prediction)),'historical_terciles':get_thresholds(db)}
