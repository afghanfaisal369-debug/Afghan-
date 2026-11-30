from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    bio: str | None
    created_at: datetime

class BioIn(BaseModel):
    bio: str = Field(max_length=300)

class PostIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)

class PostOut(BaseModel):
    id: int
    content: str
    author_id: int
    author_username: str
    created_at: datetime
    likes_count: int
    comments_count: int
    reposts_count: int

class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    parent_id: int | None = None

class CommentOut(BaseModel):
    id: int
    content: str
    user_id: int
    username: str
    post_id: int
    parent_id: int | None
    created_at: datetime
