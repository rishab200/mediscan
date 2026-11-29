from passlib.context import CryptContext
from jose import jwt
import os
from dotenv import load_dotenv
from datetime import datetime,timedelta
pwd_context=CryptContext(schemes=["bcrypt"],deprecated="auto")
load_dotenv()
def hash_password(password:str):
    return pwd_context.hash(password)

def verify_password(plain_password,hashed_password):
    return pwd_context.verify(plain_password,hashed_password)


SECRET_KEY=os.getenv(("SECRET_KEY"))

ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRES_MINUTES=30
def create_access_token(data:dict):
    to_encode=data.copy()
    expire=datetime.utcnow() +timedelta(minutes=ACCESS_TOKEN_EXPIRES_MINUTES)
    to_encode.update({"exp":expire})
    return jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
