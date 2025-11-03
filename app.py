from  fastapi import FastAPI,Depends,status,HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session


from models import User as UserModel
from schema import User as UserSchema,UserCreate,UserUpdate
from database import get_db,engine,Base
import service

Base.metadata.create_all(bind=engine)
app = FastAPI()

@app.post("/create_user",status_code=status.HTTP_201_CREATED)
async def create_user(user : UserCreate, db : Session = Depends(get_db)):
    existing_user = await service.existing_user(db,user.username,user.email)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="User with the given username or eamil is already exists")
    new_user = await service.create_user(db,user)
    user_token = await service.create_user_token(new_user.username,new_user.id)
    return { "user" : new_user, " token " : user_token}

@app.post("/token")
async def login_user(form_data : OAuth2PasswordRequestForm = Depends(),db : Session = Depends(get_db)):
    db_user = await service.authenticate_user(db,form_data.username,form_data.password)
    if not db_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid username or password")
    user_token = await service.create_user_token(db_user.id,db_user.username)
    return { "user" : db_user, " token " : user_token,"token_type" : "bearer"}

@app.get("/profile",response_model=UserSchema)
async def get_current_user(token : str,db : Session = Depends(get_db)):
    current_user = await service.get_current_user_from_token(db,token)
    if not current_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid token or expired token")
    return current_user


@app.put("/users/{username}")
async def update_user(username : str,token : str,user : UserUpdate,db : Session = Depends(get_db)):
   db_user = await service.get_current_user_from_token(db,token)
   if not db_user or db_user.username != username:
       raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid token or expired token")
   updated_user = await service.user_update(db,user,db_user)
    

@app.post("/reset_password/sendcode")
async def reset_password(email : str,db : Session = Depends(get_db)):
    db_user = service.existing_user(db,"",email)
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User with the given email does not exist")
    code = await service.generate_code(db,email)
    await service.fake_email(email,code)
    return code 


"597767"

@app.get("/reset_password/verifycode")
async def reset_send_code(email : str,code : str,db : Session = Depends(get_db)):
    is_valid = await service.verify_code(db,email,code)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Invalid code")
    return { "message" : "Code verified successfully"} 

@app.put("/reset_password/updatepassword",status_code=status.HTTP_204_NO_CONTENT)
async def update_passsword(email : str,password : str,db : Session = Depends(get_db)):
    db_user =  await service.existing_user(db,"",email)
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User with the given email does not exist")
    update_passsword = await service.update_password(db,password,db_user)
    return { "message" : "Password updated successfully"}