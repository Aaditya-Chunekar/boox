from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_

from .database import get_db
from .models import User
from .schemas import UserRegister, UserLogin, TokenResponse
from .auth import hash_password, verify_password, create_access_token, create_refresh_token, decode_token

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

@app.post("/auth/register", response_model=TokenResponse)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email or username already taken")
    db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )

@app.post("/auth/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@app.get("/me")
def read_current_user(current_user: User = Depends(get_current_user)):
    return {"id": str(current_user.id), "email": current_user.email, "username": current_user.username}

from .ingest import search_open_library, ingest_book
from .schemas import BookOut
from .models import Book, BookAuthor, Author

@app.get("/api/books/search", response_model=list[BookOut])
def search_books(q: str, db: Session = Depends(get_db)):
    local_matches = db.query(Book).filter(Book.title.ilike(f"%{q}%")).limit(10).all()

    if len(local_matches) < 5:
        docs = search_open_library(q, limit=10)
        for doc in docs:
            ingest_book(db, doc)
        local_matches = db.query(Book).filter(Book.title.ilike(f"%{q}%")).limit(10).all()

    results = []
    for book in local_matches:
        authors = (
            db.query(Author.name)
            .join(BookAuthor, BookAuthor.author_id == Author.id)
            .filter(BookAuthor.book_id == book.id)
            .all()
        )
        results.append(BookOut(
            id=str(book.id),
            slug=book.slug,
            title=book.title,
            description=book.description,
            cover_url=book.cover_url,
            first_publish_year=book.first_publish_year,
            authors=[a[0] for a in authors],
        ))
    return results