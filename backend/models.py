import os
import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "questions.db")
engine = create_engine(f"sqlite:///{DATABASE_URL}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    type = Column(String(50), default="单选题")
    subject = Column(String(100), default="")
    difficulty = Column(String(20), default="中")
    options = Column(JSON, default=None)
    answer = Column(Text, default="")
    explanation = Column(Text, default="")
    tags = Column(JSON, default=list)
    prompt_options = Column(JSON, default=dict)
    education_level = Column(String(50), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    image_count = Column(Integer, default=0)
    audio_path = Column(String(500), default="")
    video_path = Column(String(500), default="")
    compose_status = Column(String(20), default="none")


def init_db():
    Base.metadata.create_all(bind=engine)
    # Migration: add missing columns
    import sqlalchemy as sa
    from sqlalchemy import inspect
    insp = inspect(engine)
    cols = [c["name"] for c in insp.get_columns("questions")]
    mig = sa.text
    with engine.connect() as conn:
        if "video_path" not in cols:
            conn.execute(mig("ALTER TABLE questions ADD COLUMN video_path VARCHAR(500) DEFAULT ''"))
        if "compose_status" not in cols:
            conn.execute(mig("ALTER TABLE questions ADD COLUMN compose_status VARCHAR(20) DEFAULT 'none'"))
        conn.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_sync():
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(20), default="user")
    city = Column(String(100), default="")
    store = Column(String(100), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class City(Base):
    __tablename__ = "cities"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)

class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    city_id = Column(Integer, default=0)

class RegCode(Base):
    __tablename__ = "reg_codes"
    id = Column(Integer, primary_key=True)
    code = Column(String(100), unique=True, nullable=False)
    level = Column(Integer, default=1)
    used = Column(Integer, default=0)
    created_by = Column(Integer, default=0)
    used_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    used_at = Column(DateTime, nullable=True)

def init_full_db():
    Base.metadata.create_all(bind=engine)
    insp = __import__("sqlalchemy").inspect(engine)
    cols = [c["name"] for c in insp.get_columns("questions")]
    for col, typ in [("video_path","VARCHAR(500)"),("compose_status","VARCHAR(20)")]:
        if col not in cols:
            with engine.connect() as c: c.execute(__import__("sqlalchemy").text(f"ALTER TABLE questions ADD COLUMN {col} {typ} DEFAULT ''"))
    # Create dev admin if not exists
    from sqlalchemy.orm import Session as S
    db = S(bind=engine)
    if not db.query(User).filter(User.role=="dev_admin").first():
        import hashlib, secrets
        pwd = "admin888"
        h = hashlib.sha256(pwd.encode()).hexdigest()
        db.add(User(username="admin",password_hash=h,role="dev_admin"))
        db.commit()
    db.close()
