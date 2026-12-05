from datetime import datetime, timezone
from sqlalchemy import Column,Integer,String,Date,DateTime,Float,ForeignKey,Enum,CheckConstraint,Index,UniqueConstraint,func,select
from sqlalchemy.orm import relationship
from .database import Base

class Stakeholder(Base):
    __tablename__='stakeholders'
    user_id=Column(Integer,primary_key=True,autoincrement=True)
    name=Column(String(100),nullable=False)
    role=Column(Enum('Fleet Manager','City Commuter',name='role_enum'),nullable=False)
    station_zone=Column(String(100))
    created_at=Column(DateTime,server_default=func.now(),nullable=False)
    predictions=relationship('Prediction',back_populates='stakeholder')

class BikeDataset(Base):
    __tablename__='bike_dataset'
    record_id=Column(Integer,primary_key=True,autoincrement=True)
    instant=Column(Integer,nullable=False,unique=True)
    dteday=Column(Date,nullable=False,index=True)
    season=Column(Integer,nullable=False)
    yr=Column(Integer,nullable=False)
    mnth=Column(Integer,nullable=False)
    hr=Column(Integer,nullable=False,index=True)
    holiday=Column(Integer,nullable=False)
    weekday=Column(Integer,nullable=False)
    workingday=Column(Integer,nullable=False)
    weathersit=Column(Integer,nullable=False)
    temp=Column(Float,nullable=False)
    atemp=Column(Float,nullable=False)
    hum=Column(Float,nullable=False)
    windspeed=Column(Float,nullable=False)
    casual=Column(Integer,nullable=False)
    registered=Column(Integer,nullable=False)
    cnt=Column(Integer,nullable=False)
    __table_args__=(CheckConstraint('cnt >= 0',name='ck_dataset_count'),)

class Prediction(Base):
    __tablename__='predictions'
    prediction_id=Column(Integer,primary_key=True,autoincrement=True)
    user_id=Column(Integer,ForeignKey('stakeholders.user_id'),nullable=False,index=True)
    dteday=Column(Date,nullable=False)
    season=Column(Integer,nullable=False)
    yr=Column(Integer,nullable=False)
    mnth=Column(Integer,nullable=False)
    hr=Column(Integer,nullable=False)
    holiday=Column(Integer,nullable=False)
    weekday=Column(Integer,nullable=False)
    workingday=Column(Integer,nullable=False)
    weathersit=Column(Integer,nullable=False)
    temp=Column(Float,nullable=False)
    atemp=Column(Float,nullable=False)
    hum=Column(Float,nullable=False)
    windspeed=Column(Float,nullable=False)
    predicted_bikes=Column(Integer,nullable=False)
    demand_level=Column(Enum('Low','Moderate','High',name='demand_level_enum'),nullable=False)
    operator_note=Column(String(500),nullable=False,default='')
    created_at=Column(DateTime,server_default=func.now(),nullable=False,index=True)
    stakeholder=relationship('Stakeholder',back_populates='predictions')
    __table_args__=(CheckConstraint('predicted_bikes >= 0',name='ck_prediction_nonnegative'),)


def seed_stakeholders(session):
    for name,role in [('Fleet Manager Demo','Fleet Manager'),('City Commuter Demo','City Commuter')]:
        if not session.scalar(select(Stakeholder).where(Stakeholder.role==role)):
            session.add(Stakeholder(name=name,role=role,station_zone='Demo region'))
    session.commit()

def create_prediction(session, user_id, dteday, values, count, level):
    row=Prediction(user_id=user_id,dteday=dteday,predicted_bikes=count,demand_level=level,**values)
    session.add(row);session.commit();session.refresh(row)
    return row

def get_prediction(session, prediction_id):
    return session.get(Prediction,prediction_id)

def update_prediction_note(session,prediction_id,note):
    row=get_prediction(session,prediction_id)
    if row is None:return None
    row.operator_note=note;session.commit();session.refresh(row)
    return row

def delete_prediction(session,prediction_id):
    row=get_prediction(session,prediction_id)
    if row is None:return False
    session.delete(row);session.commit();return True
