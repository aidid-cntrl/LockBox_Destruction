import asyncio
from decimal import Decimal
import uuid

from fastapi import HTTPException
import httpx
import pytest
import pytest_asyncio

login_url = "http://127.0.0.1:8000/login/login"
transaction_url = "http://127.0.0.1:8000/transaction/send_money"


@pytest_asyncio.fixture
async def client():  
        async with httpx.AsyncClient() as client:
                    yield client

@pytest.fixture
def getting_headers(client):
        async def _getting_headers():
                
            email = f"test_{str(uuid.uuid4())[:8]}@gmail.com"
            password = "Password@123"
            data = {"email":email, "password":password}
        
            await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)
                        
            result = await client.post("http://127.0.0.1:8000/login/login", json=data)
            
            headers = {"Authorization":f"Bearer {result.json()}"}

            return headers

        return _getting_headers

@pytest.fixture
def getting_account(client,getting_headers):
        async def _getting_account():

            headers = await getting_headers()

            response = await client.get("http://127.0.0.1:8000/login/user_details",headers = headers)

            return {"id":response.json()["id"], "email":response.json()["email"], "headers": headers}
       
        return _getting_account

@pytest.fixture
def getting_wallets_account(client):
        async def _getting_wallets_account(headers):
                 
            response = await client.get("http://127.0.0.1:8000/wallets/wallet_details",headers = headers)

            return response
       
        return _getting_wallets_account

@pytest.fixture
def add_money_to_wallet(client,getting_account):
    async def _add_money_to_Wallet():

        account = await getting_account()

        key = str(uuid.uuid4())

        headers = {**account["headers"], "Idempotency-key":key}

        data = {"payment":10000}

        await client.post("http://127.0.0.1:8000/wallets/add_money", json=data, headers=headers)

        return account
    
    return _add_money_to_Wallet

@pytest.mark.asyncio
async def test_transaction(client,getting_account,add_money_to_wallet):

    sender = await add_money_to_wallet()
    receiver = await getting_account()

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":100}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    response = await client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)

    assert response.status_code == 200

@pytest.mark.asyncio
@pytest.mark.parametrize("payment,status_code",[(-50,422),(0,422)])
async def test_neg_zero_transaction(client,getting_account,add_money_to_wallet,payment,status_code):

    sender = await add_money_to_wallet()
    receiver = await getting_account()

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":payment}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    response = await client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)

    assert response.status_code == status_code


@pytest.mark.asyncio
async def test_own_transaction(client,getting_account,add_money_to_wallet):

    sender = await add_money_to_wallet()

    data = {"transfer_account_id":sender["id"], "transfer_account_email":sender["email"], "payment":100}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    response = await client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_not_existing_account_transaction(client,getting_account,add_money_to_wallet):

    sender = await add_money_to_wallet()
    receiver = await getting_account()
    non_existing_email = f"test_{str(uuid.uuid4())[:8]}@gmail.com"

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":non_existing_email, "payment":100}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    response = await client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)

    assert response.status_code == 404

@pytest.mark.asyncio
async def test_not_enough_money_transaction(client,getting_account,add_money_to_wallet):

    sender = await add_money_to_wallet()
    receiver = await getting_account()

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":20000}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    response = await client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)

    assert response.status_code == 400

@pytest.mark.asyncio
async def test_transaction_asyncio(client,getting_account,add_money_to_wallet,getting_wallets_account):

    sender = await add_money_to_wallet()
    receiver = await getting_account()

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":100}

    tasks = []
    
    for i in range(1,11):
        idempotency_key = str(uuid.uuid4())
        
        headers = {**sender["headers"],
                            "Idempotency-key":f"{idempotency_key}"}
        
        response =  client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)
        tasks.append(response)

    results = await asyncio.gather(*tasks)

    balance = await getting_wallets_account(sender["headers"])

    assert sum(response.status_code == 200 for response in results) == 10
    assert balance.json()["balance"]["balance"] == "9000.00"

@pytest.mark.asyncio
async def test_transaction_idempotency(client,getting_account,add_money_to_wallet,getting_wallets_account):

    sender = await add_money_to_wallet()
    receiver = await getting_account()

    data = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":100}

    idempotency_key = str(uuid.uuid4())

    headers = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key}"}

    tasks = []
    
    for i in range(1,11):
        response =  client.post("http://127.0.0.1:8000/transaction/send_money", json = data, headers=headers)
        tasks.append(response)

    results = await asyncio.gather(*tasks)

    receiver_balance = await getting_wallets_account(receiver["headers"])

    assert sum(response.status_code == 200 for response in results) == 10
    assert receiver_balance.json()["balance"]["balance"] == "100.00"

@pytest.mark.asyncio
async def test_transaction_cocurrency(client,add_money_to_wallet,getting_wallets_account):

    sender = await add_money_to_wallet()
    receiver = await add_money_to_wallet()

    data_1 = {"transfer_account_id":receiver["id"], "transfer_account_email":receiver["email"], "payment":100}
    data_2 = {"transfer_account_id":sender["id"], "transfer_account_email":sender["email"], "payment":100}

    idempotency_key_1 = str(uuid.uuid4())
    idempotency_key_2 = str(uuid.uuid4())

    headers_1 = {**sender["headers"],
                    "Idempotency-key":f"{idempotency_key_1}"}

    headers_2 = {**receiver["headers"],
                    "Idempotency-key":f"{idempotency_key_2}"}

    response_1 =  await client.post("http://127.0.0.1:8000/transaction/send_money", json = data_1, headers=headers_1)
    response_2 =  await client.post("http://127.0.0.1:8000/transaction/send_money", json = data_2, headers=headers_2)

    receiver_balance = await getting_wallets_account(sender["headers"])
    sender_balance =  await getting_wallets_account(receiver["headers"])

    assert response_1.status_code == 200
    assert response_2.status_code == 200
    assert Decimal(sender_balance.json()["balance"]["balance"])+Decimal(receiver_balance.json()["balance"]["balance"]) == 20000.00
