from datetime import datetime
from fastapi import APIRouter,Depends,HTTPException,Form,Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session
from ..database import get_session
from ..models_db import Stakeholder,create_prediction,get_prediction,delete_prediction,update_prediction_note
from ..schemas import PredictInput,NoteUpdate
from ..ml_service import infer,get_thresholds,demand_level

router=APIRouter()

@router.post('/predict')
def predict_form(request:Request,user_id:int=Form(...),date:str=Form(...),hour:int=Form(...),weather:int=Form(...),temperature:float=Form(...),humidity:float=Form(...),feels_like:float=Form(...),wind_speed:float=Form(...),holiday:bool=Form(False),db:Session=Depends(get_session)):
    try:
        data=PredictInput.model_validate({'user_id':user_id,'date':date,'hour':hour,'weather':weather,'temperature':temperature,'humidity':humidity,'feels_like':feels_like,'wind_speed':wind_speed,'holiday':holiday})
    except ValidationError as err:
        raise HTTPException(422,str(err))
    if db.get(Stakeholder,data.user_id) is None:raise HTTPException(422,'Unknown stakeholder profile')
    features,count=infer(data)
    level=demand_level(count,get_thresholds(db))
    row=create_prediction(db,data.user_id,data.date,features,count,level)
    return RedirectResponse(f'/result/{row.prediction_id}',status_code=303)

@router.post('/api/predictions')
def create_api(payload:PredictInput,db:Session=Depends(get_session)):
    if db.get(Stakeholder,payload.user_id) is None:raise HTTPException(422,'Unknown stakeholder profile')
    features,count=infer(payload)
    row=create_prediction(db,payload.user_id,payload.date,features,count,demand_level(count,get_thresholds(db)))
    return {'prediction_id':row.prediction_id,'predicted_bikes':count,'demand_level':row.demand_level}

@router.get('/api/predictions/{prediction_id}')
def read_api(prediction_id:int,db:Session=Depends(get_session)):
    row=get_prediction(db,prediction_id)
    if row is None:raise HTTPException(404,'Prediction not found')
    return {'prediction_id':row.prediction_id,'predicted_bikes':row.predicted_bikes,'operator_note':row.operator_note,'demand_level':row.demand_level}

@router.patch('/api/predictions/{prediction_id}')
def update_api(prediction_id:int,body:NoteUpdate,db:Session=Depends(get_session)):
    row=update_prediction_note(db,prediction_id,body.operator_note)
    if row is None:raise HTTPException(404,'Prediction not found')
    return {'prediction_id':row.prediction_id,'operator_note':row.operator_note}

@router.delete('/api/predictions/{prediction_id}')
def delete_api(prediction_id:int,db:Session=Depends(get_session)):
    if not delete_prediction(db,prediction_id):raise HTTPException(404,'Prediction not found')
    return {'deleted':True}
