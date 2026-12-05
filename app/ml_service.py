from functools import lru_cache
from pathlib import Path
from datetime import date
import joblib
import numpy as np
import pandas as pd
from sqlalchemy import select,func
from .models_db import BikeDataset

FEATURES=['season','yr','mnth','hr','holiday','weekday','workingday','weathersit','temp','atemp','hum','windspeed']
MODEL_FILE=Path(__file__).resolve().parents[1]/'model.pkl'

@lru_cache(maxsize=1)
def get_model():
    model=joblib.load(MODEL_FILE)  # load only trusted local model artifacts
    expected=list(getattr(model,'feature_names_in_',[]))
    if expected and expected!=FEATURES:
        raise RuntimeError(f'Model schema mismatch: {expected}')
    return model

def bike_season(day:date)->int:
    md=(day.month,day.day)
    if (3,21)<=md<(6,21):return 2
    if (6,21)<=md<(9,23):return 3
    if (9,23)<=md<(12,21):return 4
    return 1

def features_for(payload, hour=None):
    d=payload.date
    weekday=(d.weekday()+1)%7
    holiday=int(payload.holiday)
    data={
        'season':bike_season(d),'yr':d.year-2011,'mnth':d.month,
        'hr':int(payload.hour if hour is None else hour),'holiday':holiday,
        'weekday':weekday,'workingday':int(weekday not in (0,6) and not holiday),
        'weathersit':payload.weather,'temp':payload.temperature/41.0,
        'atemp':payload.feels_like/50.0,'hum':payload.humidity/100.0,
        'windspeed':payload.wind_speed/67.0
    }
    return data

def infer(payload):
    features=features_for(payload)
    X=pd.DataFrame([features],columns=FEATURES)
    prediction=float(get_model().predict(X)[0])
    if not np.isfinite(prediction):raise ValueError('The model returned a non-finite prediction')
    return features,max(0,round(prediction))

def curve(payload):
    rows=[features_for(payload,h) for h in range(24)]
    preds=get_model().predict(pd.DataFrame(rows,columns=FEATURES))
    return [max(0,round(float(p))) for p in preds]

def get_thresholds(session):
    # Exact historical terciles of hourly counts, not arbitrary cutoffs.
    values=list(session.scalars(select(BikeDataset.cnt).order_by(BikeDataset.cnt)))
    if not values:return None
    return (int(np.quantile(values,1/3)),int(np.quantile(values,2/3)))

def demand_level(count,thresholds):
    if thresholds is None:return 'Moderate'
    if count<thresholds[0]:return 'Low'
    if count<thresholds[1]:return 'Moderate'
    return 'High'
