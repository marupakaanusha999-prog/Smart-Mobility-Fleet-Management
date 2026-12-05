from datetime import date
from typing import Literal
from pydantic import BaseModel,Field,model_validator

class PredictInput(BaseModel):
    user_id:int=Field(ge=1)
    date:date
    hour:int=Field(ge=0,le=23)
    weather:int=Field(ge=1,le=4)
    temperature:float=Field(ge=-8,le=41)
    humidity:float=Field(ge=0,le=100)
    feels_like:float=Field(ge=-16,le=50)
    wind_speed:float=Field(ge=0,le=67)
    holiday:bool=False
    @model_validator(mode='after')
    def supported_year(self):
        if self.date.year not in (2011,2012):
            raise ValueError('The trained model supports the historical 2011–2012 encoding only.')
        return self

class NoteUpdate(BaseModel):
    operator_note:str=Field(max_length=500)
