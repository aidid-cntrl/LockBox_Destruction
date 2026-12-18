


creating_account_url = "http://127.0.0.1:8000/accounts/create_account"
getting_account_details_url = "http://127.0.0.1:8000/login/user_details"
login_url = "http://127.0.0.1:8000/login/login"

import asyncio
import json
import uuid
from fastapi import HTTPException
import httpx
import pytest
from main import app


def create_email():

    email = f"test_{str(uuid.uuid4())[:8]}@gmail.com"
    password = "Password@123"
    data = {"email":email, "password":password}

    return data

@pytest.mark.asyncio
async def test_create_account():
    async with httpx.AsyncClient() as client:

        data = create_email()

        result = await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        assert result.status_code == 200
        assert result.json()["user"]['id'] > 0
        assert result.json()["user"]['email'] == data['email']

@pytest.mark.asyncio
async def test_login():
    async with httpx.AsyncClient() as client:
           
        data = create_email()

        await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        result = await client.post("http://127.0.0.1:8000/login/login", json=data)

        assert result.status_code == 200
        assert isinstance(result.json(),str)

@pytest.mark.asyncio
async def test_getting_account():

        async with httpx.AsyncClient() as client:

            data = create_email()
            
            await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)
            
            result = await client.post("http://127.0.0.1:8000/login/login", json=data)

            headers = {"Authorization":f"Bearer {result.json()}"}
  
            response = await client.get("http://127.0.0.1:8000/login/user_details",headers = headers)
           
            assert response.status_code == 200
            assert response.json()['email'] == data['email']
            assert response.json()['id'] > 0

@pytest.mark.asyncio
async def test_duplicate_create_account():
    async with httpx.AsyncClient() as client:

        data = create_email()

        await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        result = await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        assert result.status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize("password",["Ab1$", "Abcde1$", "abcdef1$", "ABCDEF1$", 
                                     "Abcdefg$", "Abcdefg1", "Abcdef1#", "Abc def1$", "Abcdef1$-", ""])
async def test_weak_passwor_create_account(password):
    async with httpx.AsyncClient() as client:

        data = create_email()
        data["password"] = password

        result = await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        assert result.status_code == 422

@pytest.mark.asyncio
async def test_login_with_wrong_password():
    async with httpx.AsyncClient() as client:
           
        data = create_email()

        await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)

        data["password"] = "Password@1234"

        result = await client.post("http://127.0.0.1:8000/login/login", json=data)

        assert result.status_code == 401

@pytest.mark.asyncio
async def test_getting_account_without_token():

        async with httpx.AsyncClient() as client:

            data = create_email()
            
            await client.post("http://127.0.0.1:8000/accounts/create_account", json=data)
            
            await client.post("http://127.0.0.1:8000/login/login", json=data)

            response = await client.get("http://127.0.0.1:8000/login/user_details")
           
            assert response.status_code == 401

