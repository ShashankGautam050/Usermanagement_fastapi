from pydantic import BaseModel,constr
from datetime import datetime
class UserBase(BaseModel):
    username : str
    email : str

class UserCreate(UserBase):
    password : constr(max_length=72) # type: ignore


class User(UserBase):
    created_at : datetime

    class Config:
        orm_mode = True

class UserUpdate(BaseModel):
    email : str | None = None
    # password : constr(max_length=72) | None = None  # type: ignore