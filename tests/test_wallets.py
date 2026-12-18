


adding_money_url = "http://127.0.0.1:8000/wallets/add_money"
getting_wallet_account_details_url = "http://127.0.0.1:8000/wallets/wallet_details"
login_url = "http://127.0.0.1:8000/login/login"


import asyncio
import json
import uuid
from fastapi import HTTPException
import httpx
import pytest
import pytest_asyncio

@pytest_asyncio.fixture
async def client():  
        async with httpx.AsyncClient() as client:
                    yield client

@pytest.fixture
def getting_account(client):
        async def _getting_account():
                
            email = f"test_{str(uuid.uuid4())[:8]}@gmail.com"
            password = "Password@123"
            data = {"email":email, "password":password}
        
            await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)
                        
            result = await client.post("http://127.0.0.1:8000/login/login", json=data)
            
            headers = {"Authorization":f"Bearer {result.json()}"}
              
            response = await client.get("http://127.0.0.1:8000/login/user_details",headers = headers)

            return {"id":response.json()["id"], "email":response.json()["email"], "headers": headers}
       
        return _getting_account

@pytest.mark.asyncio
async def test_add_money_to_wallet(client,getting_account):
    account = await getting_account()

    key = str(uuid.uuid4())

    headers = {**account["headers"], "Idempotency-key":key}

    data = {"payment":50}

    response = await client.post("http://127.0.0.1:8000/wallets/add_money", json=data, headers=headers)

 
    assert response.status_code == 200
    assert response.json()["balance"]["balance"] == '50.00'

@pytest.mark.asyncio
async def test_wallet_details(client,getting_account):
        
        account = await getting_account()
        headers = account["headers"]

        response = await client.get("http://127.0.0.1:8000/wallets/wallet_details", headers=headers)

        assert response.status_code == 200

       
@pytest.mark.asyncio
async def test_add_money_to_wallet_idempotency(client,getting_account):
    account = await getting_account()

    key = str(uuid.uuid4())

    headers = {**account["headers"], "Idempotency-key":key}

    data = {"payment":50}

    tasks = []

    for i in range(1,6):

        tasks.append(client.post("http://127.0.0.1:8000/wallets/add_money", json=data, headers=headers))

    results = await asyncio.gather(*tasks)
 
    assert sum(response.status_code == 200 for response in results) == 5

    assert all(response.json()["balance"]["balance"] == '50.00' for response in results) 