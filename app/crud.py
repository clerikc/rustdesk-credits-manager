from sqlalchemy.orm import Session
from typing import List, Optional

from app import models, schemas
from app.auth import get_password_hash

# User CRUD operations
def get_user(db: Session, user_id: int) -> Optional[models.User]:
    """Get user by ID."""
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    """Get user by username."""
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    """Get user by email."""
    return db.query(models.User).filter(models.User.email == email).first()

def get_all_users(db: Session, skip: int = 0, limit: int = 100) -> List[models.User]:
    """Get all users with pagination."""
    return db.query(models.User).order_by(models.User.created_at.desc()).offset(skip).limit(limit).all()

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    """Create new user."""
    # Check if user already exists
    if get_user_by_username(db, username=user.username):
        raise ValueError("Пользователь с таким именем уже существует")
    if get_user_by_email(db, email=user.email):
        raise ValueError("Пользователь с таким email уже существует")
    
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        hashed_password=hashed_password,
        is_admin=user.is_admin
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate) -> Optional[models.User]:
    """Update user information."""
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    
    if "password" in update_data:
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

def toggle_user_admin(db: Session, user_id: int) -> Optional[models.User]:
    """Toggle user admin status."""
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    db_user.is_admin = not db_user.is_admin
    db.commit()
    db.refresh(db_user)
    return db_user

def toggle_user_active(db: Session, user_id: int) -> Optional[models.User]:
    """Toggle user active status."""
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    db_user.is_active = not db_user.is_active
    db.commit()
    db.refresh(db_user)
    return db_user

def delete_user(db: Session, user_id: int) -> bool:
    """Delete user."""
    db_user = get_user(db, user_id)
    if not db_user:
        return False
    
    db.delete(db_user)
    db.commit()
    return True

# Credential CRUD operations
def get_credential(db: Session, credential_id: int) -> Optional[models.Credential]:
    """Get credential by ID."""
    return db.query(models.Credential).filter(models.Credential.id == credential_id).first()

def get_user_credentials(db: Session, user_id: int) -> List[models.Credential]:
    """Get all credentials for a user."""
    return (
        db.query(models.Credential)
        .filter(models.Credential.user_id == user_id)
        .order_by(models.Credential.created_at.desc())
        .all()
    )

def get_all_credentials(db: Session, skip: int = 0, limit: int = 100) -> List[models.Credential]:
    """Get all credentials with pagination."""
    return (
        db.query(models.Credential)
        .order_by(models.Credential.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

def create_credential(db: Session, credential: schemas.CredentialCreate, user_id: int) -> models.Credential:
    """Create new credential for user."""
    db_credential = models.Credential(
        **credential.dict(),
        user_id=user_id
    )
    db.add(db_credential)
    db.commit()
    db.refresh(db_credential)
    return db_credential

def update_credential(db: Session, credential_id: int, credential_update: schemas.CredentialUpdate) -> Optional[models.Credential]:
    """Update credential."""
    db_credential = get_credential(db, credential_id)
    if not db_credential:
        return None
    
    update_data = credential_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(db_credential, field, value)
    
    db.commit()
    db.refresh(db_credential)
    return db_credential

def toggle_credential_active(db: Session, credential_id: int) -> Optional[models.Credential]:
    """Toggle credential active status."""
    db_credential = get_credential(db, credential_id)
    if not db_credential:
        return None
    
    db_credential.is_active = not db_credential.is_active
    db.commit()
    db.refresh(db_credential)
    return db_credential

def delete_credential(db: Session, credential_id: int) -> bool:
    """Delete credential."""
    db_credential = get_credential(db, credential_id)
    if not db_credential:
        return False
    
    db.delete(db_credential)
    db.commit()
    return True

def get_recent_users(db: Session, limit: int = 5) -> List[models.User]:
    """Get recently created users."""
    return (
        db.query(models.User)
        .order_by(models.User.created_at.desc())
        .limit(limit)
        .all()
    )