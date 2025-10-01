# auth.py (MySQL via SQLAlchemy + PyMySQL)
from __future__ import annotations
import os, binascii, secrets, hashlib, datetime
from typing import Optional, Tuple, Dict, Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from functools import lru_cache

# ----- Engine / URL -----
def _mysql_url() -> str:
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    db   = os.getenv("MYSQL_DB", "gemini_chat")
    user = os.getenv("MYSQL_USER")
    pwd  = os.getenv("MYSQL_PWD")
    if not user or not pwd:
        raise RuntimeError("MYSQL_USER / MYSQL_PWD not set in environment.")
    return f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}?charset=utf8mb4"

@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(
        _mysql_url(),
        pool_size=5,
        max_overflow=5,
        pool_recycle=1800,      # recycle every 30 min
        pool_pre_ping=True,     # keep connections healthy
    )

# ----- Password hashing (scrypt) -----
def hash_password(plain: str) -> Tuple[str, str]:
    salt = secrets.token_bytes(16)
    key  = hashlib.scrypt(password=plain.encode("utf-8"),
                          salt=salt, n=2**14, r=8, p=1, dklen=32)
    return binascii.hexlify(key).decode(), binascii.hexlify(salt).decode()

def verify_password(plain: str, pw_hash_hex: str, salt_hex: str) -> bool:
    salt    = binascii.unhexlify(salt_hex.encode())
    derived = hashlib.scrypt(password=plain.encode("utf-8"),
                             salt=salt, n=2**14, r=8, p=1, dklen=32)
    # normalize case once here
    return binascii.hexlify(derived).decode().upper() == pw_hash_hex.upper()

# ----- CRUD / Auth -----
def create_user(username: str, email: str, password: str, role: str = "user") -> Tuple[bool, str]:
    if not username or not email or not password:
        return False, "All fields are required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."

    # (Optional) canonicalize usernames to lower
    username = username.strip()
    email    = email.strip().lower()

    pw_hash_hex, salt_hex = hash_password(password)
    sql = """
        INSERT INTO users (username, email, pw_hash, pw_salt, role)
        VALUES (:u, :e, UNHEX(:ph), UNHEX(:ps), :r)
    """
    try:
        with get_engine().begin() as conn:
            conn.execute(text(sql), {"u": username, "e": email,
                                     "ph": pw_hash_hex, "ps": salt_hex, "r": role})
        return True, "Account created. You can log in now."
    except IntegrityError as e:
        # 1062 = duplicate key
        if getattr(e.orig, "args", [None])[0] == 1062:
            return False, "Username or email already exists."
        return False, "Could not create user."

def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    sql = """
      SELECT id, username, email,
             HEX(pw_hash) AS pw_hash,
             HEX(pw_salt) AS pw_salt,
             role
      FROM users
      WHERE username = :u
    """
    with get_engine().connect() as conn:
        row = conn.execute(text(sql), {"u": username.strip()}).mappings().one_or_none()
        return dict(row) if row else None

def authenticate(username: str, password: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    user = get_user_by_username(username)
    if not user:
        return False, None, "Invalid username or password."
    if not verify_password(password, user["pw_hash"], user["pw_salt"]):
        return False, None, "Invalid username or password."

    with get_engine().begin() as conn:
        conn.execute(
            text("UPDATE users SET last_login_at = :ts WHERE id = :id"),
            {"ts": datetime.datetime.utcnow(), "id": user["id"]}
        )

    profile = {"id": user["id"], "username": user["username"],
               "email": user["email"], "role": user["role"]}
    return True, profile, "Login successful."
