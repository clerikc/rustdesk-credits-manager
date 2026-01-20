#!/usr/bin/env python3
"""
Database initialization script.
Creates admin user and test users if they don't exist.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app import models, crud, schemas
from app.auth import get_password_hash

def init_database():
    """Initialize database with default data."""
    # Create all tables
    models.Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("🔧 Инициализация базы данных...")
        
        # Check if admin exists
        admin = crud.get_user_by_username(db, username="admin")
        
        if not admin:
            # Create admin user
            admin_user = schemas.UserCreate(
                username="admin",
                email="admin@company.com",
                full_name="Администратор системы",
                password="Admin123!",  # Change this in production!
                is_admin=True
            )
            
            try:
                admin = crud.create_user(db, admin_user)
                print("✅ Администратор создан:")
                print(f"   👤 Логин: admin")
                print(f"   🔐 Пароль: Admin123!")
                print("\n⚠️  ВНИМАНИЕ: Обязательно смените пароль после первого входа!")
            except ValueError as e:
                print(f"❌ Ошибка создания администратора: {e}")
        
        # Create test users
        test_users = [
            {
                "username": "user1",
                "email": "user1@company.com",
                "full_name": "Иванов Иван Иванович",
                "password": "User123!",
                "is_admin": False
            },
            {
                "username": "user2",
                "email": "user2@company.com",
                "full_name": "Петров Петр Петрович",
                "password": "User123!",
                "is_admin": False
            },
            {
                "username": "user3",
                "email": "user3@company.com",
                "full_name": "Сидорова Анна Владимировна",
                "password": "User123!",
                "is_admin": False
            },
            {
                "username": "user4",
                "email": "user4@company.com",
                "full_name": "Козлов Дмитрий Сергеевич",
                "password": "User123!",
                "is_admin": False
            },
            {
                "username": "user5",
                "email": "user5@company.com",
                "full_name": "Николаева Екатерина Андреевна",
                "password": "User123!",
                "is_admin": False
            }
        ]
        
        created_count = 0
        for user_data in test_users:
            user = crud.get_user_by_username(db, username=user_data["username"])
            if not user:
                try:
                    user_schema = schemas.UserCreate(**user_data)
                    crud.create_user(db, user_schema)
                    created_count += 1
                    print(f"✅ Тестовый пользователь {user_data['username']} создан")
                except ValueError as e:
                    print(f"❌ Ошибка создания пользователя {user_data['username']}: {e}")
        
        if created_count > 0:
            print(f"\n🎉 Создано тестовых пользователей: {created_count}")
        
        # Create sample credentials for admin
        admin_credentials = crud.get_user_credentials(db, user_id=admin.id if admin else 1)
        if not admin_credentials:
            sample_credentials = [
                {
                    "rustdesk_address": "rustdesk.company.com",
                    "rustdesk_password": "SecurePass123",
                    "description": "Основной сервер для удаленного доступа",
                    "is_active": True
                },
                {
                    "rustdesk_address": "192.168.1.100",
                    "rustdesk_password": "BackupPass456",
                    "description": "Резервный сервер",
                    "is_active": True
                }
            ]
            
            for cred_data in sample_credentials:
                credential = schemas.CredentialCreate(**cred_data)
                crud.create_credential(db, credential, user_id=admin.id if admin else 1)
            print("✅ Добавлены тестовые учетные данные для администратора")
        
        print("\n✨ Инициализация базы данных завершена успешно!")
        print("=" * 50)
        print("\nДоступ к приложению:")
        print(f"📱 Адрес: http://localhost:8000")
        print(f"👤 Администратор: логин 'admin', пароль 'Admin123!'")
        print(f"👥 Тестовые пользователи: user1-user5, пароль 'User123!'")
        print("\n⚠️  Безопасность:")
        print("   1. Смените пароль администратора после первого входа")
        print("   2. Измените SECRET_KEY в .env файле")
        print("   3. Используйте SSL в продакшене")
        
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_database()