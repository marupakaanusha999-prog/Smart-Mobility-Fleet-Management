from fastapi import APIRouter,Request,Depends,HTTPException,Query
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from ..database import get_session
from ..models_db import BikeDataset,Prediction,Stakeholder,get_prediction
from ..ml_service import curve,get_thresholds
from ..schemas import PredictInput
from datetime import date

router=APIRouter()

def render(request,name,**context):
    return request.app.state.templates.TemplateResponse(request,name,context)

@router.get('/')
def dashboard(request:Request,db:Session=Depends(get_session)):
    records=db.scalar(select(func.count()).select_from(BikeDataset))
    average=db.scalar(select(func.avg(BikeDataset.cnt)))
    total=db.scalar(select(func.count()).select_from(Prediction))
    high=db.scalar(select(func.count()).select_from(Prediction).where(Prediction.demand_level=='High'))
    profiles=db.scalars(select(Stakeholder).order_by(Stakeholder.user_id)).all()
    return render(request,'home.html',records=records,average=average,total=total,high=high,profiles=profiles)

@router.get('/predict')
def predict_page(request:Request,db:Session=Depends(get_session)):
    profiles=db.scalars(select(Stakeholder).order_by(Stakeholder.user_id)).all()
    return render(request,'predict.html',profiles=profiles)

@router.get('/result/{prediction_id}')
def result_page(prediction_id:int,request:Request,db:Session=Depends(get_session)):
    row=get_prediction(db,prediction_id)
    if row is None:raise HTTPException(404,'Prediction not found')
    payload=PredictInput(user_id=row.user_id,date=row.dteday,hour=row.hr,weather=row.weathersit,temperature=row.temp*41,humidity=row.hum*100,feels_like=row.atemp*50,wind_speed=row.windspeed*67,holiday=bool(row.holiday))
    values=curve(payload)
    matched=db.execute(select(func.avg(BikeDataset.cnt),func.count()).where(BikeDataset.hr==row.hr,BikeDataset.weathersit==row.weathersit,BikeDataset.season==row.season)).one()
    mean,n=matched
    comparable=round(float(mean),1) if n>=5 and mean is not None else None
    thresholds=get_thresholds(db)
    peak=max(range(24),key=lambda i:values[i])
    minimum=min(range(24),key=lambda i:values[i])
    note=('Prepare fleet capacity ahead of the predicted peak; station inventory is not modeled.' if row.stakeholder.role=='Fleet Manager' else 'Consider traveling outside the predicted peak for a potentially less busy period.')
    return render(request,'result.html',row=row,curve=values,peak=peak,minimum=minimum,daily_avg=round(sum(values)/24,1),historical=comparable,similar_count=n,thresholds=thresholds,advice=note)

@router.get('/history')
def history_page(request:Request,db:Session=Depends(get_session),page:int=Query(1,ge=1),year:int|None=None,month:int|None=None,hour:int|None=None):
    q=select(BikeDataset)
    if year in (2011,2012):q=q.where(BikeDataset.yr==year-2011)
    if month is not None:q=q.where(BikeDataset.mnth==month)
    if hour is not None:q=q.where(BikeDataset.hr==hour)
    dataset=db.scalars(q.order_by(BikeDataset.instant).offset((page-1)*20).limit(20)).all()
    predictions=db.scalars(select(Prediction).order_by(Prediction.created_at.desc(),Prediction.prediction_id.desc()).limit(100)).all()
    count=db.scalar(select(func.count()).select_from(q.subquery()))
    return render(request,'history.html',dataset=dataset,predictions=predictions,page=page,count=count,year=year,month=month,hour=hour)

