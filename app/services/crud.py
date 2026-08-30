import re

from sqlmodel import Session, col, or_, and_, select, text

from app.models import Book, BookOut, Edition, EditionOut
from app.services.embedding import embed_query
from app.services.indexing import clean_persian_text

_EDITION_FIELDS = ("translator", "year", "shabak", "pages", "cover_url", "description")
_UNKNOWN = {"UNKNOWN", "Unknown", "unknown", "UNK", "N/A", "None", "null", "-"}
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _clean_field(value):
    cleaned = clean_persian_text(value)
    if not cleaned or cleaned in _UNKNOWN:
        return None
    return cleaned


def save_crawl_results(
    session: Session,
    items: list[dict[str, str]],
    source_url: str | None = None,
) -> tuple[list[Book], int]:
    """Create books and editions from crawl items. Does not commit.

    Returns (affected_books, new_edition_count). A book is a title+author work;
    an edition is one publication of it (deduped on book + publisher, missing
    publisher coalesced to one no-publisher edition per book).
    """
    affected: dict[int, Book] = {}
    new_editions = 0

    for item in items:
        title = _clean_field(item.get("title"))
        author = _clean_field(item.get("author"))
        if not title:
            continue

        book = session.exec(
            select(Book).where(Book.title == title, Book.author == author)
        ).first()
        if book is None:
            book = Book(title=title, author=author)
            session.add(book)
            session.flush()
        affected[book.id] = book

        publisher = _clean_field(item.get("publisher"))
        edition = _find_edition(session, book.id, publisher)
        if edition is None:
            edition = Edition(book_id=book.id, publisher=publisher)
            session.add(edition)
            new_editions += 1

        for field in _EDITION_FIELDS:
            value = item.get(field)
            if isinstance(value, str):
                value = _clean_field(value)
                if value is not None and field in ("year", "pages"):
                    value = value.translate(_PERSIAN_DIGITS)
                    value = int(value) if value.isdigit() else None
            if value and not getattr(edition, field):
                setattr(edition, field, value)
        if source_url and not edition.source_url:
            edition.source_url = source_url

    return list(affected.values()), new_editions


def _find_edition(session: Session, book_id: int, publisher: str | None) -> Edition | None:
    stmt = select(Edition).where(Edition.book_id == book_id)
    if publisher:
        stmt = stmt.where(Edition.publisher == publisher)
    else:
        stmt = stmt.where(Edition.publisher.is_(None))
    return session.exec(stmt).first()


def _with_editions(session: Session, books: list[Book]) -> list[BookOut]:
    if not books:
        return []

    edition_rows = session.exec(
        select(Edition)
        .where(Edition.book_id.in_([book.id for book in books]))
        .order_by(Edition.publisher)
    ).all()
    by_book: dict[int, list[EditionOut]] = {}
    for e in edition_rows:
        by_book.setdefault(e.book_id, []).append(
            EditionOut(
                id=e.id,
                publisher=e.publisher,
                translator=e.translator,
                year=e.year,
                pages=e.pages,
                shabak=e.shabak,
                cover_url=e.cover_url,
                description=e.description,
                source_url=e.source_url,
            )
        )

    return [
        BookOut(id=b.id, title=b.title, author=b.author, editions=by_book.get(b.id, []))
        for b in books
    ]


def get_book(session: Session, book_id: int) -> BookOut | None:
    book = session.get(Book, book_id)
    if book is None:
        return None
    return _with_editions(session, [book])[0]


def search_books(
    session: Session,
    query: str,
    limit: int = 10,
    offset: int = 0,
    author: str | None = None,
    publisher: str | None = None,
) -> list[BookOut]:
    clean_q = clean_persian_text(query)
    terms = [t for t in re.split(r"\s+", clean_q) if t]

    clauses = []
    for term in terms:
        pattern = f"%{term}%"
        clauses.append(
            or_(
                col(Book.title).ilike(pattern),
                col(Book.author).ilike(pattern),
                col(Edition.publisher).ilike(pattern),
            )
        )

    clean_author = clean_persian_text(author)
    if clean_author:
        clauses.append(Book.author == clean_author)
    clean_publisher = clean_persian_text(publisher)
    if clean_publisher:
        clauses.append(Edition.publisher == clean_publisher)

    statement = (
        select(Book)
        .join(Edition, Edition.book_id == Book.id, isouter=True)
        .group_by(Book.id)
        .offset(offset)
        .limit(limit)
    )
    if clauses:
        statement = statement.where(and_(*clauses))
    if terms:
        full_pattern = f"%{clean_q}%"
        statement = statement.order_by(
            col(Book.title).ilike(full_pattern).desc(),
            col(Book.author).ilike(full_pattern).desc(),
            col(Book.title),
        )
    else:
        statement = statement.order_by(col(Book.title))

    return _with_editions(session, session.exec(statement).all())


def book_filters(session: Session) -> dict[str, list[str]]:
    def distinct_names(column) -> list[str]:
        stmt = (
            select(column)
            .where(column.is_not(None), column != "", column != "UNKNOWN")
            .distinct()
            .order_by(column)
        )
        return list(session.exec(stmt).all())

    return {
        "authors": distinct_names(Book.author),
        "publishers": distinct_names(Edition.publisher),
    }


def semantic_search_books(session: Session, query: str, limit: int = 10) -> list[BookOut]:
    clean_q = clean_persian_text(query)
    if not clean_q:
        return []

    query_vector = embed_query(clean_q)

    sql = text("""
        SELECT
            b.id,
            b.title,
            b.author
        FROM book_embeddings AS be
        JOIN books AS b ON b.id = be.book_id
        ORDER BY be.embedding <=> CAST(:query_vector AS vector) ASC
        LIMIT :limit
    """)

    rows = session.execute(
        sql,
        {
            "query_vector": str(query_vector),
            "limit": limit,
        },
    ).mappings().all()

    books = [Book(id=r["id"], title=r["title"], author=r["author"]) for r in rows]
    return _with_editions(session, books)
