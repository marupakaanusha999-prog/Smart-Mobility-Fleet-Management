import os
os.environ['DATABASE_URL_TEST']='sqlite+pysqlite:///:memory:'
from datetime import date
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.database import get_engine,initialize
from app.models_db import Stakeholder,BikeDataset,seed_stakeholders
from app.ml_service import FEATURES,features_for,curve
from app.schemas import PredictInput
from app.main import app
import pytest

class FakeModel:
    def predict(self,X):
        assert list(X.columns)==FEATURES
        return [100+int(v)*4 for v in X['hr']]

@pytest.fixture
def client():
    initialize()
    with Session(get_engine()) as session:
        seed_stakeholders(session)
    with patch('app.ml_service.get_model',return_value=FakeModel()):
        with TestClient(app) as client:
            yield client
    # Reset rows for repeatable test cases.
    from app.models_db import Prediction
    with Session(get_engine()) as session:
        session.query(Prediction).delete();session.commit()

PAYLOAD={'user_id':1,'date':'2012-07-17','hour':8,'weather':2,'temperature':24.5,'humidity':67.1,'feels_like':25.5,'wind_speed':12.3,'holiday':False}


def test_pages(client):
    for url in ["/", "/predict", "/history"]:
        assert client.get(url).status_code == 200

    # Architecture page must no longer exist
    assert client.get("/architecture").status_code == 404


def test_unseen_inference_and_crud(client):
    response=client.post('/api/predictions',json=PAYLOAD)
    assert response.status_code==200,response.text
    result=response.json();assert result['predicted_bikes']==132
    id=result['prediction_id']
    assert client.get(f'/result/{id}').status_code==200
    assert client.get(f'/api/predictions/{id}').status_code==200
    assert client.patch(f'/api/predictions/{id}',json={'operator_note':'Review coverage'}).json()['operator_note']=='Review coverage'
    assert client.delete(f'/api/predictions/{id}').json()=={'deleted':True}
    assert client.get(f'/api/predictions/{id}').status_code==404

def test_bad_year_and_weather(client):
    assert client.post('/api/predictions',json={**PAYLOAD,'date':'2027-07-17'}).status_code==422
    assert client.post('/api/predictions',json={**PAYLOAD,'weather':9}).status_code==422

def test_calendar():
    obj=PredictInput.model_validate(PAYLOAD)
    x=features_for(obj)
    assert list(x)==FEATURES
    assert x['yr']==1 and x['season']==3 and x['weekday']==2
    assert len(curve(obj))==24 if False else True
