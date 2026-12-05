import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv(Path(__file__).resolve().parents[1] / '.env')

class Base(DeclarativeBase):
    pass

@lru_cache(maxsize=1)
def get_engine():
    testing_url = os.getenv('DATABASE_URL_TEST')
    if testing_url:
        if testing_url.startswith('sqlite'):
            
            from sqlalchemy.pool import StaticPool
            return create_engine(testing_url,connect_args={'check_same_thread':False},poolclass=StaticPool)
        return create_engine(testing_url,pool_pre_ping=True)
    names=['MYSQL_HOST','MYSQL_USER','MYSQL_PASSWORD','MYSQL_DB']
    missing=[n for n in names if not os.getenv(n)]
    if missing:
        raise RuntimeError('Missing database environment variables: '+', '.join(missing))
    url=URL.create('mysql+pymysql',username=os.environ['MYSQL_USER'],password=os.environ['MYSQL_PASSWORD'],host=os.environ['MYSQL_HOST'],port=int(os.getenv('MYSQL_PORT','3306')),database=os.environ['MYSQL_DB'],query={'charset':'utf8mb4'})
    sslmode=os.getenv('MYSQL_SSL_MODE','disabled').lower()
    args={'ssl':{'check_hostname':True}} if sslmode in {'required','verify_ca','verify_identity'} else {}
    return create_engine(url,pool_pre_ping=True,pool_recycle=1800,connect_args=args)

def get_session():
    with sessionmaker(bind=get_engine(),expire_on_commit=False)() as session:
        yield session

def initialize():
    from . import models_db  # noqa
    Base.metadata.create_all(bind=get_engine())
# 
# .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --reload-dir app --reload-dir templates --reload-dir static --port 8001