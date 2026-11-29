from sqlalchemy import Column, Integer, String

try:
    from health_analyser.database import Base
except ModuleNotFoundError:
    from database import Base

class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True,index=True)
    email=Column(String,unique=True)
    hashed_password=Column(String)

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    user_id = Column(String)
    doc_id = Column(String)
    role = Column(String)  # "user" or "assistant"
    message = Column(String)