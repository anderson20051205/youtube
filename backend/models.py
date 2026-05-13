from typing import Optional, List
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    password: str
    videos: List["Video"] = Relationship(back_populates="user")

class Category(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    videos: List["Video"] = Relationship(back_populates="category")

class Video(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    url: str  # URL de S3
    thumbnail_url: Optional[str] = None
    views: int = 0
    user_id: int = Field(foreign_key="user.id")
    category_id: int = Field(foreign_key="category.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    user: User = Relationship(back_populates="videos")
    category: Category = Relationship(back_populates="videos")
    comments: List["Comment"] = Relationship(back_populates="video")

class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    content: str
    user_id: int = Field(foreign_key="user.id")
    video_id: int = Field(foreign_key="video.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    user: User = Relationship()
    video: Video = Relationship(back_populates="comments")