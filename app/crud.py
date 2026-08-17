from sqlmodel import Session, col, or_, select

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


def search_books(session: Session, query: str) -> list[Book]:
    pattern = f"%{query}%"
    statement = (
        select(Book)
        .where(
            or_(
                col(Book.title).ilike(pattern),
                col(Book.author).ilike(pattern),
            )
        )
        .order_by(col(Book.title))
    )
    return list(session.exec(statement).all())