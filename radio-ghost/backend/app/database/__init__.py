from sqlmodel import SQLModel, create_engine, Session
from app.models.broadcast import Broadcast

engine = create_engine("sqlite:///radio_ghost.db")

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session