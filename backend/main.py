from fastapi import FastAPI, File, UploadFile, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select
from pydantic import BaseModel
import shutil
import os
from datetime import datetime

from db import init_db, get_session
from models import User, Category, Video, Comment
from s3_utils import subir_a_s3, eliminar_de_s3

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db()

# Modelo para subir por URL
class VideoCreate(BaseModel):
    title: str
    url: str
    thumbnail_url: str = None
    description: str = ""
    category_id: int = 1

@app.get("/")
def root():
    return {"message": "AnderTube API"}

@app.get("/videos")
def get_videos(session: Session = Depends(get_session)):
    return session.exec(select(Video)).all()

@app.get("/videos/{video_id}")
def get_video(video_id: int, session: Session = Depends(get_session)):
    video = session.get(Video, video_id)
    if not video:
        raise HTTPException(404, "No encontrado")
    video.views += 1
    session.add(video)
    session.commit()
    return video

@app.get("/videos/{video_id}/comments")
def get_comments(video_id: int, session: Session = Depends(get_session)):
    return session.exec(select(Comment).where(Comment.video_id == video_id)).all()

@app.post("/videos/{video_id}/comments")
def add_comment(video_id: int, content: str, session: Session = Depends(get_session)):
    comment = Comment(content=content, video_id=video_id, user_id=1)
    session.add(comment)
    session.commit()
    return {"message": "OK"}

@app.get("/categories")
def get_categories(session: Session = Depends(get_session)):
    return session.exec(select(Category)).all()

@app.get("/categories/{cat_id}/videos")
def get_videos_by_category(cat_id: int, session: Session = Depends(get_session)):
    return session.exec(select(Video).where(Video.category_id == cat_id)).all()

@app.get("/videos/search")
def search_videos(query: str, session: Session = Depends(get_session)):
    return session.exec(select(Video).where(Video.title.contains(query))).all()

@app.get("/videos/{video_id}/recommended")
def get_recommended(video_id: int, session: Session = Depends(get_session)):
    video = session.get(Video, video_id)
    if not video:
        return []
    return session.exec(select(Video).where(Video.category_id == video.category_id, Video.id != video_id).limit(10)).all()

# ⭐ NUEVO: Subir video por URL
@app.post("/videos/add")
def add_video_by_url(video: VideoCreate, session: Session = Depends(get_session)):
    nuevo = Video(
        title=video.title,
        url=video.url,
        thumbnail_url=video.thumbnail_url,
        description=video.description,
        category_id=video.category_id,
        user_id=1
    )
    session.add(nuevo)
    session.commit()
    session.refresh(nuevo)
    return {"message": "Video agregado", "id": nuevo.id, "url": nuevo.url}

# Subir archivo (original)
@app.post("/upload")
async def upload_video(
    title: str = Form(...),
    description: str = Form(""),
    category_id: int = Form(1),
    video_file: UploadFile = File(...),
    thumbnail_file: UploadFile = File(None),
    session: Session = Depends(get_session)
):
    video_path = f"/tmp/{video_file.filename}"
    with open(video_path, "wb") as f:
        shutil.copyfileobj(video_file.file, f)
    
    s3_key = f"videos/{int(datetime.utcnow().timestamp())}_{video_file.filename}"
    video_url = subir_a_s3(video_path, s3_key, video_file.content_type or "video/mp4")
    os.remove(video_path)
    
    if not video_url:
        raise HTTPException(500, "Error subiendo video")
    
    thumb_url = None
    if thumbnail_file and thumbnail_file.filename:
        thumb_path = f"/tmp/{thumbnail_file.filename}"
        with open(thumb_path, "wb") as f:
            shutil.copyfileobj(thumbnail_file.file, f)
        thumb_key = f"thumbnails/{int(datetime.utcnow().timestamp())}_{thumbnail_file.filename}"
        thumb_url = subir_a_s3(thumb_path, thumb_key, thumbnail_file.content_type or "image/jpeg")
        os.remove(thumb_path)
    
    video = Video(title=title, url=video_url, thumbnail_url=thumb_url, category_id=category_id, user_id=1)
    session.add(video)
    session.commit()
    session.refresh(video)
    return {"message": "Subido", "id": video.id, "url": video_url, "thumbnail_url": thumb_url}

@app.delete("/videos/{video_id}")
def delete_video(video_id: int, session: Session = Depends(get_session)):
    video = session.get(Video, video_id)
    if not video:
        raise HTTPException(404, "No encontrado")
    session.delete(video)
    session.commit()
    return {"message": "Eliminado"}
