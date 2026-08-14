from fastapi import APIRouter, HTTPException
from sqlmodel import select

from training_project.models import Author
from training_project.database import SessionDep

router = APIRouter()

@router.post("/authors/", tags=['authors'], response_model=Author)
def create_author(author: Author, session: SessionDep):
    session.add(author)
    session.commit()
    session.refresh(author)
    return author


@router.get("/authors/", tags=['authors'], response_model=list[Author])
def read_authors(session: SessionDep):
    authors = session.exec(select(Author)).all()
    return authors

@router.get("/authors/{author_id}", tags=['authors'], response_model=Author)
def read_author(author_id: int, session: SessionDep):
    author = session.get(Author, author_id)
    if not author:
        raise HTTPException(status_code=404, detail='author not found')
    return author

@router.delete("/authors/{author_id}")
def delete_author(author_id: int, session: SessionDep):
    author = session.get(Author, author_id)
    if not author:
        raise HTTPException(status_code=404, detail='author not found')
    session.delete(author)
    session.commit()
    return {"ok": True}
    