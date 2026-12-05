from pathlib import Path
import pandas as pd
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from app.database import initialize,get_engine
from app.models_db import BikeDataset,seed_stakeholders

def run():
    initialize()
    path=Path(__file__).resolve().parent/'hour.csv'
    df=pd.read_csv(path,parse_dates=['dteday'])
    if len(df)!=17379:raise RuntimeError(f'Expected 17,379 rows but received {len(df)}')
    with Session(get_engine()) as db:
        seed_stakeholders(db)
        # Safe to rerun: skip historical instants already present.
        seen=set(db.scalars(select(BikeDataset.instant)))
        added=0
        for record in df.to_dict('records'):
            instant=int(record['instant'])
            if instant in seen:continue
            record['dteday']=record['dteday'].date()
            db.add(BikeDataset(**record));seen.add(instant);added+=1
            if added%1000==0:db.commit()
        db.commit()
        count=db.scalar(select(func.count()).select_from(BikeDataset))
        print(f'Imported {added} new rows. Historical database total: {count}')
if __name__=='__main__':run()
