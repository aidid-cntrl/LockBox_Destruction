

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError 
from db import get_db
from models import Users, Wallets
from schemas import incoming_account_request, outgoing_account_request
from sqlalchemy.ext.asyncio import AsyncSession

from oauth2 import get_password_hash

router = APIRouter(prefix='/accounts', tags=['Accounts'])

@router.post("/create_account")
async def create_account(data: incoming_account_request, db:AsyncSession = Depends(get_db)):

    account =await db.scalar(select(Users).where(Users.email==data.email))

    if account:
    
        raise HTTPException(status_code=400, detail="Email already taken")
    
    else:

        try:
            hashed_password = get_password_hash(data.password)

            new_account=Users(email= data.email, password= hashed_password)

            db.add(new_account)
            await db.flush()

            wallets_account = Wallets(account_id=new_account.id,balance=0)

            db.add(wallets_account)
            await db.commit()
            
        except IntegrityError:
                    await db.rollback()
                    account =await db.scalar(select(Users).where(Users.email==data.email))
                    
                    if account:
                        
                            raise HTTPException(status_code=400, detail="Email already taken")

        except SQLAlchemyError:
            await db.rollback()
            raise HTTPException(status_code=500, detail="Could not register account")

    return {"message":"Successfully created user account and wallet's account",
            "user":outgoing_account_request.model_validate(new_account)}

