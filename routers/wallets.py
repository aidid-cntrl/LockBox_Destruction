
from fastapi import APIRouter, Depends, HTTPException, Header
from redis_fastapi import rate_limit
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from db import get_db
from models import Transfers, Users, Wallets
from schemas import incoming_wallet_request
from oauth2 import  get_current_user

router = APIRouter(prefix='/wallets', tags=['Wallets'])

@router.post("/add_money", dependencies=[
    Depends(rate_limit("2/minute", scope="wallets:burst")),
    Depends(rate_limit("100/hour", scope="wallets:sustained"))])
async def add_money(data:incoming_wallet_request, db:AsyncSession = Depends(get_db), account:Users = Depends(get_current_user), idempotency_key:str = Header()):
  
    try:
            key_sisuation = await db.scalar(select(Transfers).where(Transfers.idempotency_key==idempotency_key))

            if key_sisuation:
                    return {f"Successfully added money previously, id:{key_sisuation.account_id}, ammount:{key_sisuation.payment}"} # type: ignore

            else: 
                if account is None:
                    raise HTTPException(status_code=404, detail="Account not found")
        
                wallets_account = await db.scalar(update(Wallets)
                                    .where(Wallets.account_id==account.id)
                                    .values(balance=Wallets.balance+data.payment).returning(Wallets))
                await db.commit()

                new_deposit = Transfers(account_id=None, transfer_account_id=data.id, payment=data.payment,idempotency_key=idempotency_key, success=True)
                db.add(new_deposit)
                await db.commit()
                await db.refresh(new_deposit)
        
                return {f"Succesfully added money to account, current balance:{wallets_account.balance}, id:{wallets_account.account_id}"} # type: ignore

    except IntegrityError:
                await db.rollback()
                key_sisuation = await db.scalar(select(Transfers).where(Transfers.idempotency_key==idempotency_key))

                if key_sisuation is None:
                    raise HTTPException(status_code=404, detail="Couldn't send mone")

                return {f"Successfully sent money previously, id:{key_sisuation.account_id}, sent to:{key_sisuation.transfer_account_id}, ammount:{key_sisuation.payment}"}  # type: ignore

    except SQLAlchemyError:
                await db.rollback()
                raise HTTPException(status_code=500, detail="Could not update balance")
    
@router.get("/wallet_details", dependencies=[
    Depends(rate_limit("2/minute", scope="search:demo:burst")),
    Depends(rate_limit("100/hour", scope="search:demo:sustained"))])

async def wallet_details(db:AsyncSession = Depends(get_db), account:Users = Depends(get_current_user)):

    if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
    
    else:
        wallets_account = await db.scalar(select(Wallets).where(Wallets.account_id==account.id))
    
        if wallets_account is None:
                raise HTTPException(status_code=404, detail="No money in account add money")
    
        else:
            return{f"id:{wallets_account.account_id}, current balance:{wallets_account.balance}"}



