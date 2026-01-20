from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import datetime

# User schemas
class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    is_admin: bool = False

class UserCreate(UserBase):
    password: str
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Пароль должен быть не менее 8 символов')
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if not v.isalnum():
            raise ValueError('Имя пользователя должно содержать только буквы и цифры')
        return v

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    
    @validator('password')
    def validate_password(cls, v):
        if v is not None and len(v) < 8:
            raise ValueError('Пароль должен быть не менее 8 символов')
        return v

class UserInDB(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class User(UserInDB):
    pass

# Credential schemas
class CredentialBase(BaseModel):
    rustdesk_address: str
    rustdesk_password: str
    description: Optional[str] = None
    is_active: bool = True

class CredentialCreate(CredentialBase):
    pass

class CredentialUpdate(BaseModel):
    rustdesk_address: Optional[str] = None
    rustdesk_password: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class CredentialInDB(CredentialBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Credential(CredentialInDB):
    pass

# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# Login schemas
class LoginRequest(BaseModel):
    username: str
    password: str

# Response schemas
class UserWithCredentials(User):
    credentials: list[Credential] = []
    
    class Config:
        from_attributes = True