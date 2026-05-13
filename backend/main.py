from fastapi import FastAPI, File, UploadFile, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select
import shutil
from datetime import datetime

from db import init_db, get_session
from models import User, Category, Video, Comment
from s3_utils import subir_archivo, eliminar_archivo

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], 
                   allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db()

# ───── VIDEOS ─────
@app.get("/videos")
def get_videos(session: Session = Depends(get_session)):
    videos = session.exec(select(Video)).all()
    return videos

@app.post("/upload")
async def upload_video(
    title: str = Form(...),
    description: str = Form(""),
    category_id: int = Form(1),
    video: UploadFile = File(...),
    thumbnail: UploadFile = File(None),
    session: Session = Depends(get_session)
):
    # Guardar video temporal
    with open(f"/tmp/{video.filename}", "wb") as f:
        shutil.copyfileobj(video.file, f)
    
    # Subir a S3
    url = subir_archivo(f"/tmp/{video.filename}", 
                       f"videos/{video.filename}", 
                       video.content_type)
    
    if not url:
        raise HTTPException(500, "Error subiendo a S3")
    
    # Subir thumbnail si hay
    thumb_url = None
    if thumbnail:
        with open(f"/tmp/{thumbnail.filename}", "wb") as f:
            shutil.copyfileobj(thumbnail.file, f)
        thumb_url = subir_archivo(f"/tmp/{thumbnail.filename}",
                                 f"thumbnails/{thumbnail.filename}",
                                 thumbnail.content_type)
    
    # Guardar en BD
    nuevo_video = Video(
        title=title,
        description=description,
        url=url,
        thumbnail_url=thumb_url,
        category_id=category_id,
        user_id=1
    )
    session.add(nuevo_video)
    session.commit()
    
    return {"mensaje": "Video subido", "url": url}

@app.delete("/videos/{video_id}")
def delete_video(video_id: int, session: Session = Depends(get_session)):
    video = session.get(Video, video_id)
    if not video:
        raise HTTPException(404, "No encontrado")
    
    # Eliminar de S3
    key = video.url.split("amazonaws.com/")[1]
    eliminar_archivo(key)
    
    session.delete(video)
    session.commit()
    return {"mensaje": "Eliminado"}

# ───── COMENTARIOS ─────
@app.get("/videos/{video_id}/comments")
def get_comments(video_id: int, session: Session = Depends(get_session)):
    comments = session.exec(
        select(Comment).where(Comment.video_id == video_id)
    ).all()
    return comments

@app.post("/videos/{video_id}/comments")
def add_comment(video_id: int, content: str, 
                session: Session = Depends(get_session)):
    comment = Comment(content=content, video_id=video_id, user_id=1)
    session.add(comment)
    session.commit()
    return {"mensaje": "Comentario añadido"}

# ───── CATEGORÍAS ─────
@app.get("/categories")
def get_categories(session: Session = Depends(get_session)):
    return session.exec(select(Category)).all()

@app.get("/categories/{cat_id}/videos")
def get_videos_by_category(cat_id: int, 
                           session: Session = Depends(get_session)):
    return session.exec(
        select(Video).where(Video.category_id == cat_id)
    ).all()