from fastapi import APIRouter, HTTPException
from sqlmodel import select

from training_project.models import Publisher
from training_project.database import SessionDep

router = APIRouter()

@router.post("/publishers/", tags=['publishers'], response_model=Publisher)
def create_publisher(publisher: Publisher, session: SessionDep):
    session.add(publisher)
    session.commit()
    session.refresh(publisher)
    return publisher


@router.get("/publishers/", tags=['publishers'], response_model=list[Publisher])
def read_publishers(session: SessionDep):
    publishers = session.exec(select(Publisher)).all()
    return publishers

@router.get("/publishers/{publisher_id}", tags=['publishers'], response_model=Publisher)
def read_publisher(publisher_id: int, session: SessionDep):
    publisher = session.get(Publisher, publisher_id)
    if not publisher:
        raise HTTPException(status_code=404, detail='publisher not found')
    return publisher

@router.delete("/publishers/{publisher_id}")
def delete_publisher(publisher_id: int, session: SessionDep):
    publisher = session.get(Publisher, publisher_id)
    if not publisher:
        raise HTTPException(status_code=404, detail='publisher not found')
    session.delete(publisher)
    session.commit()
    return {"ok": True}
    