from datetime import datetime, timedelta
from datetime import datetime
from sqlalchemy.orm import Session
from models import User as UserModel,ResetPassword as RPModel
from schema import User as UserSchema,UserCreate,UserUpdate
from datetime import timedelta
from jose import jwt,JWTError
from fastapi import Depends
from passlib.context import CryptContext
from random import randint
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = "MY_SECRET_KEY"
ALGORITHM = "HS256"
EXPIRY_MINUTES = 60 * 24 

bcrypt_context = CryptContext(schemes=["bcrypt"])
oauth_bearer = OAuth2PasswordBearer(tokenUrl="token")
async def existing_user(db : Session, username : str, email : str):
    db_user = db.query(UserModel).filter(UserModel.username == username).first()
    if db_user:
        return db_user
    db_user = db.query(UserModel).filter(UserModel.email == email).first()
    if db_user:
        return db_user
    return None


#create jwt 
# jwt = { encoded data + secret key + algorithm}
async def create_user_token(id : int, username : str):
    encode = { "sub" : username, "id" : id,}
    expires = datetime.utcnow() + timedelta(minutes=EXPIRY_MINUTES)
    encode.update({"exp" : expires})
    return jwt.encode(encode, SECRET_KEY,algorithm=ALGORITHM)

# get current user from the token 
async def get_current_user_from_token(db: Session,token : str = Depends(oauth_bearer)):
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username : str = payload.get('sub')
        id : int = payload.get('id')
        exp_timestamp: int = payload.get("exp")  # JWT exp is a timestamp

        if exp_timestamp is None or datetime.utcnow().timestamp() > exp_timestamp:
            return None  # token expired

        if username is None or id is None:
            return None

        db_user = db.query(UserModel).filter(UserModel.id == id).first()
        return db_user
    except JWTError:
        return None
    

async def create_user(db : Session,user : UserCreate):
    db_user = UserModel(
        username = user.username,
        email = user.email,
        hashed_password = bcrypt_context.hash(user.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

#authenticate user
async def authenticate_user(db : Session, username : str, password : str):
    db_user = db.query(UserModel).filter(UserModel.username == username).first()
    if not db_user:
        return False
    if not bcrypt_context.verify(password,db_user.hashed_password):
        return False
    return db_user

#update user 
async def user_update(db : Session , user : UserUpdate,db_user : UserModel):
    if user.email:
        db_user.email = user.email or db_user.email
    # if user.password:
    #     db_user.hashed_password = bcrypt_context.hash(user.password)
    db.commit()
    db.refresh(db_user)
    return db_user

async def generate_code(db : Session,email : str):
    code = str(randint(100000,999999))

    db_reset = db.query(RPModel).filter(RPModel.email == email).first()
    if db_reset:
        db_reset.code = code
    else:
        db_reset = RPModel(email=email,code=code)
        db.add(db_reset)
    db.commit()
    return code

async def verify_code(db : Session,email : str,code : str):
    db_reset = db.query(RPModel).filter(RPModel.email == email).first()
    if not db_reset:
        return False
    return db_reset.code == code 

async def fake_email(email : str,code : str):
    print(f"Sending code to {email} ")

async def update_password(db : Session,new_password : str,user : UserModel):
    user.hashed_password = bcrypt_context.hash(new_password)
    db.commit()
    db.refresh(user)
    return user
