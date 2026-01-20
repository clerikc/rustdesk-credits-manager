from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional

from app import models, schemas, crud, auth
from app.database import SessionLocal, engine
from app.auth import get_current_user, get_current_admin

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="RustDesk Credentials Manager")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    credentials = crud.get_user_credentials(db, user_id=current_user.id)
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": current_user,
            "credentials": credentials
        }
    )

@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(
    request: Request,
    current_user: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    users = crud.get_all_users(db)
    return templates.TemplateResponse(
        "admin_panel.html",
        {
            "request": request,
            "users": users,
            "current_user": current_user
        }
    )

# API endpoints
@app.post("/api/login")
async def login_for_access_token(
    request: Request,
    form_data: dict,
    db: Session = Depends(get_db)
):
    user = auth.authenticate_user(db, form_data["username"], form_data["password"])
    if not user:
        raise HTTPException(status_code=400, detail="Неправильное имя пользователя или пароль")
    
    access_token = auth.create_access_token(data={"sub": user.username})
    
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@app.post("/api/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie(key="access_token")
    return response

@app.post("/api/users")
async def create_user(
    user_data: dict,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    user = schemas.UserCreate(**user_data)
    return crud.create_user(db=db, user=user)

@app.post("/api/credentials")
async def create_credential(
    credential_data: dict,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    credential = schemas.CredentialCreate(**credential_data)
    return crud.create_credential(db=db, credential=credential, user_id=current_user.id)

@app.get("/api/credentials/my")
async def get_my_credentials(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return crud.get_user_credentials(db, user_id=current_user.id)
# API endpoints for users
@app.get("/api/users/{user_id}")
async def get_user_details(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Get user details by ID."""
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return user

@app.post("/api/users/{user_id}/toggle-admin")
async def toggle_user_admin_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Toggle user admin status."""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя изменить свои права")
    
    user = crud.toggle_user_admin(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return {"message": "Права администратора обновлены", "is_admin": user.is_admin}

@app.post("/api/users/{user_id}/toggle-status")
async def toggle_user_active_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Toggle user active status."""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя деактивировать себя")
    
    user = crud.toggle_user_active(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return {"message": "Статус пользователя обновлен", "is_active": user.is_active}

# API endpoints for credentials
@app.get("/api/credentials/{credential_id}")
async def get_credential_details(
    credential_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get credential details by ID."""
    credential = crud.get_credential(db, credential_id=credential_id)
    if not credential:
        raise HTTPException(status_code=404, detail="Учетные данные не найдены")
    
    # Check permission
    if not current_user.is_admin and credential.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    
    return credential

@app.post("/api/credentials/user/{user_id}")
async def add_user_credential(
    user_id: int,
    credential_data: dict,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Add credential for user (admin only)."""
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    credential = schemas.CredentialCreate(**credential_data)
    return crud.create_credential(db, credential, user_id=user_id)

@app.put("/api/credentials/{credential_id}")
async def update_credential(
    credential_id: int,
    credential_data: dict,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Update credential (admin only)."""
    credential = crud.get_credential(db, credential_id=credential_id)
    if not credential:
        raise HTTPException(status_code=404, detail="Учетные данные не найдены")
    
    credential_update = schemas.CredentialUpdate(**credential_data)
    updated = crud.update_credential(db, credential_id=credential_id, credential_update=credential_update)
    if not updated:
        raise HTTPException(status_code=500, detail="Ошибка обновления")
    
    return updated

@app.post("/api/credentials/{credential_id}/toggle-status")
async def toggle_credential_status(
    credential_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Toggle credential active status."""
    credential = crud.toggle_credential_active(db, credential_id=credential_id)
    if not credential:
        raise HTTPException(status_code=404, detail="Учетные данные не найдены")
    
    return {"message": "Статус обновлен", "is_active": credential.is_active}

@app.delete("/api/credentials/{credential_id}")
async def delete_credential(
    credential_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """Delete credential."""
    success = crud.delete_credential(db, credential_id=credential_id)
    if not success:
        raise HTTPException(status_code=404, detail="Учетные данные не найдены")
    
    return {"message": "Учетные данные удалены"}

# Route for user credentials page
@app.get("/user/{user_id}/credentials", response_class=HTMLResponse)
async def view_user_credentials(
    request: Request,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_admin)
):
    """View user credentials page."""
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    credentials = crud.get_user_credentials(db, user_id=user_id)
    recent_users = crud.get_recent_users(db, limit=5)
    
    return templates.TemplateResponse(
        "user_credentials.html",
        {
            "request": request,
            "user": user,
            "credentials": credentials,
            "recent_users": recent_users
        }
    )

# Route for create user page
@app.get("/create-user", response_class=HTMLResponse)
async def create_user_page(
    request: Request,
    current_user: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Create new user page."""
    recent_users = crud.get_recent_users(db, limit=5)
    return templates.TemplateResponse(
        "create_user.html",
        {
            "request": request,
            "recent_users": recent_users,
            "current_user": current_user
        }
    )