
import oauth2 


import time
from datetime import timedelta

import jwt
import pytest

from oauth2 import ALGORITHM, SECRET_KEY, create_token, get_password_hash, verify_password


def test_hash_is_not_plain_password():

    password = "Password@1234"
    hashed = get_password_hash(password)

    assert password!=hashed

def test_same_password_gives_different_hashes():

    password = "Password@1234"

    assert get_password_hash(password)!=get_password_hash(password)


def test_right_password_passes():

    password = "Password@1234"

    hashed = get_password_hash(password)

    assert verify_password(password, hashed) is True

def test_wrong_password_fails():

     password = "Password@1234"
     wrong_password = "Password@1"
     hashed = get_password_hash(password)

     assert verify_password(wrong_password, hashed) is False

@pytest.mark.asyncio
async def test_token_has_email():

    expire_time = timedelta(minutes=15)
    
    token = await create_token(data={'sub':"test_a098bbf0@gmail.com"},expire_time=expire_time)

    payload = jwt.decode(token,SECRET_KEY, algorithms=[ALGORITHM])

    assert payload['sub'] == "test_a098bbf0@gmail.com"

@pytest.mark.asyncio
async def test_token_has_expiry():

    expire_time = timedelta(minutes=15)
        
    token = await create_token(data={'sub':"test_a098bbf0@gmail.com"},expire_time=expire_time)
    
    payload = jwt.decode(token,SECRET_KEY, algorithms=[ALGORITHM])
    
    assert abs(payload['exp'] - (time.time()+15*60)) < 10

@pytest.mark.asyncio
async def test_expired_token_rejected():

    expire_time = timedelta(minutes=-3)
            
    token = await create_token(data={'sub':"test_a098bbf0@gmail.com"},expire_time=expire_time)
        
    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

@pytest.mark.asyncio
async def test_changed_token_rejected():
    expire_time = timedelta(minutes=15)
                
    token = await create_token(data={'sub':"test_a098bbf0@gmail.com"},expire_time=expire_time)

    token = token[:-3]
            
    with pytest.raises(jwt.InvalidTokenError):
            jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

@pytest.mark.asyncio
async def test_wrong_key_rejected():

    expire_time = timedelta(minutes=15)
                
    token = await create_token(data={'sub':"test_a098bbf0@gmail.com"},expire_time=expire_time)
            
    with pytest.raises(jwt.InvalidTokenError):
            jwt.decode(token, "wrong_key@", algorithms=[ALGORITHM])
