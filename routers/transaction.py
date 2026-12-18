

from sqlalchemy.exc import IntegrityError

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from db import get_db
from models import Transfers, Users, Wallets
from schemas import incoming_transfer_request, outgoing_transfer_request
from sqlalchemy.ext.asyncio import AsyncSession

from oauth2 import get_current_user

from redis_fastapi import rate_limit

router = APIRouter(prefix='/transaction',tags=['Transaction'])

@router.post("/send_money", dependencies=[
    Depends(rate_limit("2000/minute", scope="transaction:burst")),
    Depends(rate_limit("10000/hour", scope="transaction:sustained"))],)

async def send_money(data:incoming_transfer_request, db:AsyncSession = Depends(get_db),
                    sendee_account:Users = Depends(get_current_user), idempotency_key:str = Header()):
        
        try:
            sendee_wallet_account = await db.scalar(select(Wallets).where(Wallets.account_id==sendee_account.id))

            key_sisuation = await db.scalar(select(Transfers).where(Transfers.idempotency_key==idempotency_key))

            if key_sisuation:
                
                return {"message":"successfully sent money",
                        "transaction": outgoing_transfer_request.model_validate(key_sisuation)} # type: ignore

            else:
                receiver_account = await db.scalar(select(Users).where((Users.id==data.transfer_account_id)&(Users.email==data.transfer_account_email)))

                if sendee_account is None:
                    raise HTTPException(status_code=404, detail="Your account doesn't exist.")
        
                elif receiver_account is None:
                   raise HTTPException(status_code=404, detail="Receiver's account doesn't exist.")

                elif receiver_account.id == sendee_account.id:
                    raise HTTPException(status_code=400, detail="Receiver's account can't be same as your account")

                else:
                    sendee_wallet_account = await db.scalar(select(Wallets).where(Wallets.account_id==sendee_account.id))
            
                    if sendee_wallet_account.balance < data.payment: # type: ignore
                       raise HTTPException(status_code=400, detail="Your account doesn't have enough money.")

                    if sendee_account.id<receiver_account.id:
                            smaller_id = sendee_account.id
                            bigger_id = receiver_account.id
                    else:
                            smaller_id = receiver_account.id
                            bigger_id = sendee_account.id

                    if smaller_id == sendee_account.id:
                        sendee_wallet_account = await db.scalar(update(Wallets).
                                                                where((Wallets.account_id==sendee_account.id) & (Wallets.balance>=data.payment)).
                                                                values(balance = Wallets.balance-data.payment).returning(Wallets))

                        receiver_wallet_account = await db.scalar(update(Wallets).
                                                                where(Wallets.account_id==receiver_account.id).
                                                                values(balance = Wallets.balance+data.payment).returning(Wallets))
                    
                    if bigger_id == sendee_account.id:
                        receiver_wallet_account = await db.scalar(update(Wallets).
                                                    where(Wallets.account_id==receiver_account.id).
                                                    values(balance = Wallets.balance+data.payment).returning(Wallets))

                        sendee_wallet_account = await db.scalar(update(Wallets).
                                                        where((Wallets.account_id==sendee_account.id)&(Wallets.balance>=data.payment)).
                                                        values(balance = Wallets.balance-data.payment).returning(Wallets))
                        
                    if sendee_wallet_account is None:
                                               await db.rollback()
                                               raise HTTPException(status_code=400, detail="Your account doesn't have enough money.")

                    new_transaction = Transfers(account_id=sendee_account.id, transfer_account_id=data.transfer_account_id, payment=data.payment,idempotency_key=idempotency_key, success=True)
                    db.add(new_transaction)
                    await db.commit()
                    await db.refresh(new_transaction)

                    print(new_transaction)

                    return {"message":"successfully sent money",
                                        "transaction": outgoing_transfer_request.model_validate(new_transaction)}

        except IntegrityError:
            await db.rollback()
            key_sisuation = await db.scalar(select(Transfers).where(Transfers.idempotency_key==idempotency_key))

            if key_sisuation is None:
                raise HTTPException(status_code=404, detail="Couldn't send mone")

            return {"message":"successfully sent money",
                                    "transaction": outgoing_transfer_request.model_validate(key_sisuation)} # type: ignore
        
        except SQLAlchemyError:
            await db.rollback()
            raise HTTPException(status_code=500, detail="Couldn't send money")            
        


