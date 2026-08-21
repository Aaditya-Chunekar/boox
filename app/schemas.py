from pydantic import BaseModel, EmailStr

class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class BookOut(BaseModel):
    id: str
    slug: str
    title: str
    description: str | None
    cover_url: str | None
    first_publish_year: int | None
    authors: list[str]

    class Config:
        from_attributes = True