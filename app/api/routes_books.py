from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.database import get_session
from app.models import BookOut
from app.services.crawler import crawl_books
from app.services.crud import save_crawl_results, search_books, semantic_search_books, book_filters, get_book
from app.services.indexing import index_all_books, embed_books

router = APIRouter(prefix="/books", tags=["books"])


@router.post("/crawl", response_model=dict)
def crawl(
    session: Annotated[Session, Depends(get_session)],
    url: Annotated[str, Query(min_length=1)],
) -> dict:
    books = crawl_books(url)
    affected, inserted = save_crawl_results(session, books, source_url=url)
    indexed = embed_books(session, affected)
    session.commit()
    return {"found": len(books), "inserted": inserted, "indexed": indexed}


@router.post("/index")
def index_all(
    session: Session = Depends(get_session),
) -> dict:
    count = index_all_books(session)
    return {"indexed_books": count, "dimensions": 4096}


@router.get("/filters")
def filters(
    session: Annotated[Session, Depends(get_session)],
) -> dict[str, list[str]]:
    return book_filters(session)


@router.get("/search", response_model=list[BookOut])
def lexical_search(
    session: Annotated[Session, Depends(get_session)],
    query: Annotated[str, Query()] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    author: Annotated[str | None, Query()] = None,
    publisher: Annotated[str | None, Query()] = None,
) -> list[BookOut]:
    return search_books(
        session,
        query,
        limit=limit,
        offset=offset,
        author=author,
        publisher=publisher,
    )


@router.get("/semantic-search", response_model=list[BookOut])
def semantic_search(
    session: Annotated[Session, Depends(get_session)],
    query: Annotated[str, Query(min_length=1)],
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[BookOut]:
    return semantic_search_books(session=session, query=query, limit=limit)


@router.get("/{book_id}", response_model=BookOut)
def book_detail(
    session: Annotated[Session, Depends(get_session)],
    book_id: int,
) -> BookOut:
    book = get_book(session, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
