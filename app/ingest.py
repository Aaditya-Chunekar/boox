import re
import httpx
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .models import Book, Author, BookAuthor

OPEN_LIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"


def slugify(title: str, author: str | None) -> str:
    base = f"{title}-{author}" if author else title
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    return slug


def search_open_library(query: str, limit: int = 10) -> list[dict]:
    params = {"q": query, "limit": limit, "fields": "key,title,author_name,first_publish_year,cover_i,ia,subject"}
    resp = httpx.get(OPEN_LIBRARY_SEARCH_URL, params=params, timeout=10.0)
    resp.raise_for_status()
    return resp.json().get("docs", [])


def get_or_create_author(db: Session, name: str) -> Author:
    author = db.query(Author).filter(Author.name == name).first()
    if author:
        return author
    author = Author(name=name)
    db.add(author)
    db.flush()  # get author.id without committing yet
    return author


def ingest_book(db: Session, doc: dict) -> Book:
    open_library_id = doc.get("key")  # e.g. "/works/OL45804W"

    existing = db.query(Book).filter(Book.open_library_id == open_library_id).first()
    if existing:
        return existing

    title = doc.get("title", "Unknown Title")
    author_names = doc.get("author_name", [])
    primary_author = author_names[0] if author_names else None
    cover_id = doc.get("cover_i")
    cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg" if cover_id else None

    book = Book(
        slug=slugify(title, primary_author),
        title=title,
        description=None,  # search endpoint doesn't return description; work-detail endpoint does (later enhancement)
        cover_url=cover_url,
        first_publish_year=doc.get("first_publish_year"),
        open_library_id=open_library_id,
    )
    db.add(book)
    db.flush()  # get book.id

    for name in author_names:
        author = get_or_create_author(db, name)
        db.add(BookAuthor(book_id=book.id, author_id=author.id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # race condition: another request ingested this book first, fetch it
        return db.query(Book).filter(Book.open_library_id == open_library_id).first()

    db.refresh(book)
    return book