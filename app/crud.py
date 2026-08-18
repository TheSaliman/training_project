import re

from sqlmodel import Session, col, or_, and_, select

from app.models import Book


def save_books(session: Session, books: list[dict[str, str]]) -> int:
    inserted = 0
    for item in books:
        existing = session.exec(
            select(Book).where(
                Book.title == item["title"],
                Book.author == item["author"],
            )
        ).first()

        if existing is None:
            session.add(Book(title=item["title"], author=item["author"]))
            inserted += 1

    session.commit()
    return inserted


def _search_books(session, query: str):
    terms = [t for t in re.split(r"\s+", query.strip()) if t]
    if not terms:
        return []

    per_term_clauses = []
    for term in terms:
        pattern = f"%{term}%"
        per_term_clauses.append(
            or_(
                col(Book.title).ilike(pattern),
                col(Book.author).ilike(pattern),
            )
        )

    statement = (
        select(Book)
        .where(and_(*per_term_clauses))
        .order_by(col(Book.title))
    )

    return session.exec(statement).all()