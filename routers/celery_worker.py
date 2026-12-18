
import asyncio
from contextlib import asynccontextmanager
import os

from celery import Celery
from celery.schedules import crontab
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from models import ReconciliationIssue, Transfers, Wallets
from routers import wallets

from dotenv import load_dotenv
load_dotenv()

broker_url = os.getenv("broker_url")
backend_url = os.getenv("backend_url")

celery_app = Celery("lockbox", broker=broker_url,
                      backend=backend_url)

database_url = os.getenv("database_url")

if database_url is None:
    raise RuntimeError("db not found")
else:
    print("db found")

engine = create_async_engine(database_url, echo = False)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

@asynccontextmanager
async def get_db():
    try:
        async with AsyncSessionLocal() as db:
            yield db
            
    finally:
        await engine.dispose()

@celery_app.task
def cash_calculation():
    async def work():
        async with get_db() as db:
            unique_ids = await db.scalars(select(Wallets.account_id).distinct())
            print(unique_ids)

            for i in unique_ids:
                wallets_account = await db.scalar(select(Wallets).where(Wallets.account_id == i))
                incoming = sum(await db.scalars(select(Transfers.payment).where(Transfers.transfer_account_id == i)))
                outgoing = sum(await db.scalars(select(Transfers.payment).where(Transfers.account_id == i)))
                
                if incoming - outgoing != wallets_account.balance: # type: ignore
                    new_issue = ReconciliationIssue(account_id=i, balance=wallets_account.balance, expected=(incoming - outgoing), difference=wallets_account.balance - (incoming - outgoing)) # type: ignore
                    db.add(new_issue)

            await db.commit()

    return asyncio.run(work())
    
celery_app.conf.update(timezone="Europe/London",
                       task_acks_late=True,                    
                       broker_transport_options={"visibility_timeout": 3600},)
 
celery_app.conf.beat_schedule = { 
    "late night cash calculation": { 
        "task": "routers.celery_worker.cash_calculation", 
        "schedule": crontab(hour=2, minute=0),
        #"schedule": 20
    }
} 