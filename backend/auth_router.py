import os, hashlib, datetime, hmac, base64, json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session
from models import User, City, Store, RegCode, get_db

SECRET_KEY = os.environ.get("JWT_SECRET", "l1BUxQ63dtF8bGoZXLCHuEbyh0xNs7CAQEYSqJUvJhcBWZCglB")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7

# Role hierarchy
ROLE_HIERARCHY = ["user", "admin", "super_admin", "dev_admin"]

# Register code level -> role mapping
REGCODE_LEVEL_TO_ROLE = {1: "user", 2: "admin", 3: "super_admin"}

router = APIRouter(prefix="/api/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)


# --- Schemas ---
class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    reg_code: str
    city: str = ""
    store: str = ""

class UserOut(BaseModel):
    id: int
    username: str
    role: str
    city: str
    store: str
    created_at: str
    class Config:
        from_attributes = True

class CityCreate(BaseModel):
    name: str

class StoreCreate(BaseModel):
    name: str
    city_id: int = 0

class RegCodeCreate(BaseModel):
    level: int = 1
    count: int = 1

class RegCodeOut(BaseModel):
    id: int
    code: str
    level: int
    used: int
    created_by: int
    used_by: Optional[int] = None
    created_at: str
    used_at: Optional[str] = None


# --- JWT Utils ---
def create_access_token(user_id: int, role: str) -> str:
    expire = datetime.datetime.utcnow() + datetime.timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "role": role, "exp": expire.timestamp()}
    header_b64 = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload, ensure_ascii=False).encode()).rstrip(b"=").decode()
    msg = header_b64 + "." + payload_b64
    sig = base64.urlsafe_b64encode(hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    return msg + "." + sig


def verify_token(token: str) -> dict:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token")
        header_b64, payload_b64, sig_b64 = parts
        msg = header_b64 + "." + payload_b64
        expected_sig = base64.urlsafe_b64encode(hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
        if sig_b64 != expected_sig:
            raise ValueError("Invalid signature")
        pad = 4 - len(payload_b64) % 4
        if pad != 4:
            payload_b64 += "=" * pad
        payload = json.loads(base64.urlsafe_b64decode(payload_b64).decode())
        if payload.get("exp") and payload["exp"] < datetime.datetime.utcnow().timestamp():
            raise HTTPException(status_code=401, detail="Token expired")
        return payload
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# --- Auth Dependencies ---
def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_token(credentials.credentials)
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_role(min_role: str):
    """Dependency factory: requires current user to have at least `min_role`."""
    def role_checker(user: User = Depends(get_current_user)) -> User:
        if ROLE_HIERARCHY.index(user.role) < ROLE_HIERARCHY.index(min_role):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return role_checker


def require_admin(user: User = Depends(require_role("admin"))) -> User:
    return user


def require_super_admin(user: User = Depends(require_role("super_admin"))) -> User:
    return user


def user_to_dict(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "role": u.role,
        "city": u.city or "",
        "store": u.store or "",
        "created_at": u.created_at.isoformat() if u.created_at else "",
    }


# --- Auth Endpoints ---
@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or user.password_hash != hash_password(req.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(user.id, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user),
    }


@router.post("/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    code = db.query(RegCode).filter(RegCode.code == req.reg_code, RegCode.used == 0).first()
    if not code:
        raise HTTPException(status_code=400, detail="Invalid or already used registration code")
    role = REGCODE_LEVEL_TO_ROLE.get(code.level, "user")
    if req.city:
        city = db.query(City).filter(City.name == req.city).first()
        if not city:
            raise HTTPException(status_code=400, detail=f"City '{req.city}' not found. Ask an admin to add it first.")
    if req.store:
        store = db.query(Store).filter(Store.name == req.store).first()
        if not store:
            raise HTTPException(status_code=400, detail=f"Store '{req.store}' not found. Ask an admin to add it first.")
    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        role=role,
        city=req.city,
        store=req.store,
    )
    db.add(user)
    db.flush()
    code.used = 1
    code.used_by = user.id
    code.used_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user),
    }


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return user_to_dict(user)


@router.post("/refresh")
def refresh_token(user: User = Depends(get_current_user)):
    token = create_access_token(user.id, user.role)
    return {"access_token": token, "token_type": "bearer"}


# --- User Management ---
@router.get("/users")
def list_users(search: str = "", db: Session = Depends(get_db), user: User = Depends(require_admin)):
    query = db.query(User)
    if search:
        query = query.filter(User.username.contains(search))
    users = query.order_by(User.id.desc()).all()
    return {"users": [user_to_dict(u) for u in users]}


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    new_role: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if not current_user.role == "dev_admin" and target.role == "dev_admin":
        raise HTTPException(status_code=403, detail="Cannot modify dev_admin")
    if new_role not in ROLE_HIERARCHY:
        raise HTTPException(status_code=400, detail=f"Invalid role: {new_role}")
    if ROLE_HIERARCHY.index(new_role) >= ROLE_HIERARCHY.index(current_user.role):
        if current_user.role != "dev_admin":
            raise HTTPException(status_code=403, detail="Cannot assign a role equal or higher than yours")
    if ROLE_HIERARCHY.index(target.role) >= ROLE_HIERARCHY.index(current_user.role):
        if current_user.role != "dev_admin":
            raise HTTPException(status_code=403, detail="Cannot modify users with equal or higher role")
    target.role = new_role
    db.commit()
    return {"message": "Role updated", "user": user_to_dict(target)}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.role == "dev_admin":
        raise HTTPException(status_code=403, detail="Cannot delete dev_admin")
    if ROLE_HIERARCHY.index(target.role) >= ROLE_HIERARCHY.index(current_user.role):
        if current_user.role != "dev_admin":
            raise HTTPException(status_code=403, detail="Cannot delete users with equal or higher role")
    db.delete(target)
    db.commit()
    return {"message": "User deleted"}


# --- City Management ---
@router.get("/cities")
def list_cities(db: Session = Depends(get_db)):
    cities = db.query(City).order_by(City.id).all()
    return {"cities": [{"id": c.id, "name": c.name} for c in cities]}


@router.post("/cities")
def create_city(req: CityCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    if db.query(City).filter(City.name == req.name).first():
        raise HTTPException(status_code=400, detail="City already exists")
    city = City(name=req.name)
    db.add(city)
    db.commit()
    db.refresh(city)
    return {"id": city.id, "name": city.name}


@router.put("/cities/{city_id}")
def update_city(city_id: int, req: CityCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    city = db.query(City).filter(City.id == city_id).first()
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    if req.name != city.name and db.query(City).filter(City.name == req.name).first():
        raise HTTPException(status_code=400, detail="City name already exists")
    city.name = req.name
    db.commit()
    return {"id": city.id, "name": city.name}


@router.delete("/cities/{city_id}")
def delete_city(city_id: int, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    city = db.query(City).filter(City.id == city_id).first()
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    db.delete(city)
    db.commit()
    return {"message": "City deleted"}


# --- Store Management ---
@router.get("/stores")
def list_stores(city_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Store)
    if city_id:
        query = query.filter(Store.city_id == city_id)
    stores = query.order_by(Store.id).all()
    return {"stores": [{"id": s.id, "name": s.name, "city_id": s.city_id} for s in stores]}


@router.post("/stores")
def create_store(req: StoreCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    store = Store(name=req.name, city_id=req.city_id)
    db.add(store)
    db.commit()
    db.refresh(store)
    return {"id": store.id, "name": store.name, "city_id": store.city_id}


@router.put("/stores/{store_id}")
def update_store(store_id: int, req: StoreCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    store.name = req.name
    store.city_id = req.city_id
    db.commit()
    return {"id": store.id, "name": store.name, "city_id": store.city_id}


@router.delete("/stores/{store_id}")
def delete_store(store_id: int, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    db.delete(store)
    db.commit()
    return {"message": "Store deleted"}


# --- RegCode Management ---
@router.get("/reg-codes")
def list_reg_codes(db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    codes = db.query(RegCode).order_by(RegCode.id.desc()).limit(200).all()
    result = []
    for c in codes:
        used_by_username = ""
        if c.used_by:
            u = db.query(User).filter(User.id == c.used_by).first()
            used_by_username = u.username if u else ""
        result.append({
            "id": c.id,
            "code": c.code,
            "level": c.level,
            "used": c.used,
            "created_by": c.created_by,
            "used_by": c.used_by,
            "used_by_username": used_by_username,
            "created_at": c.created_at.isoformat() if c.created_at else "",
            "used_at": c.used_at.isoformat() if c.used_at else "",
        })
    return {"reg_codes": result}


@router.post("/reg-codes")
def create_reg_codes(
    req: RegCodeCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_super_admin),
):
    import secrets
    codes = []
    for _ in range(req.count):
        code_str = secrets.token_hex(8).upper()
        code = RegCode(code=code_str, level=req.level, created_by=user.id)
        db.add(code)
        codes.append(code_str)
    db.commit()
    return {"reg_codes": codes, "count": len(codes)}


@router.delete("/reg-codes/{code_id}")
def delete_reg_code(code_id: int, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    code = db.query(RegCode).filter(RegCode.id == code_id).first()
    if not code:
        raise HTTPException(status_code=404, detail="Reg code not found")
    if code.used:
        raise HTTPException(status_code=400, detail="Cannot delete an already used registration code")
    db.delete(code)
    db.commit()
    return {"message": "Reg code deleted"}


# --- Public info for registration form ---
@router.get("/public/cities-and-stores")
def get_cities_and_stores(db: Session = Depends(get_db)):
    cities = db.query(City).order_by(City.id).all()
    stores = db.query(Store).order_by(Store.id).all()
    return {
        "cities": [{"id": c.id, "name": c.name} for c in cities],
        "stores": [{"id": s.id, "name": s.name, "city_id": s.city_id} for s in stores],
    }

