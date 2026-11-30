from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc
from .database import Base, engine, get_db
from . import models, schemas
from .security import hash_password, verify_password, create_access_token, decode_access_token

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Social Media API", version="1.0.0",
              description="Backend API: users, posts, likes, comments, follows and reposts.")
bearer = HTTPBearer(auto_error=False)

def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db)
):
    if not credentials:
        raise HTTPException(status_code=401, detail="Login required")
    user_id = decode_access_token(credentials.credentials)
    user = db.get(models.User, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user

def post_dict(db: Session, post: models.Post):
    return {
        "id": post.id, "content": post.content, "author_id": post.author_id,
        "author_username": post.author.username, "created_at": post.created_at,
        "likes_count": db.scalar(select(func.count(models.Like.id)).where(models.Like.post_id == post.id)) or 0,
        "comments_count": db.scalar(select(func.count(models.Comment.id)).where(models.Comment.post_id == post.id)) or 0,
        "reposts_count": db.scalar(select(func.count(models.Repost.id)).where(models.Repost.post_id == post.id)) or 0,
    }

@app.get("/")
def home():
    return {"message": "Social Media API is running", "docs": "/docs"}

@app.post("/auth/register", response_model=schemas.UserOut, status_code=201)
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    exists = db.scalar(select(models.User).where(
        (models.User.username == data.username) | (models.User.email == data.email.lower())
    ))
    if exists:
        raise HTTPException(409, "Username or email already registered")
    user = models.User(username=data.username, email=data.email.lower(),
                       password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return user

@app.post("/auth/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(models.User).where(models.User.username == data.username))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect username or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}

@app.get("/users/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(current_user)):
    return user

@app.patch("/users/me", response_model=schemas.UserOut)
def update_me(data: schemas.BioIn, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    user.bio = data.bio
    db.commit(); db.refresh(user)
    return user

@app.get("/users/{user_id}", response_model=schemas.UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user: raise HTTPException(404, "User not found")
    return user

@app.post("/posts", response_model=schemas.PostOut, status_code=201)
def create_post(data: schemas.PostIn, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    post = models.Post(content=data.content, author_id=user.id)
    db.add(post); db.commit(); db.refresh(post)
    return post_dict(db, post)

@app.get("/posts", response_model=list[schemas.PostOut])
def feed(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 100))
    posts = db.scalars(select(models.Post).order_by(desc(models.Post.created_at)).offset(skip).limit(limit)).all()
    return [post_dict(db, p) for p in posts]

@app.get("/posts/{post_id}", response_model=schemas.PostOut)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(models.Post, post_id)
    if not post: raise HTTPException(404, "Post not found")
    return post_dict(db, post)

@app.patch("/posts/{post_id}", response_model=schemas.PostOut)
def edit_post(post_id: int, data: schemas.PostIn, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    post = db.get(models.Post, post_id)
    if not post: raise HTTPException(404, "Post not found")
    if post.author_id != user.id: raise HTTPException(403, "You can edit only your own posts")
    post.content = data.content; db.commit(); db.refresh(post)
    return post_dict(db, post)

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    post = db.get(models.Post, post_id)
    if not post: raise HTTPException(404, "Post not found")
    if post.author_id != user.id: raise HTTPException(403, "You can delete only your own posts")
    db.delete(post); db.commit()
    return {"message": "Post deleted"}

@app.post("/posts/{post_id}/like")
def toggle_like(post_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    if not db.get(models.Post, post_id): raise HTTPException(404, "Post not found")
    like = db.scalar(select(models.Like).where(models.Like.post_id == post_id, models.Like.user_id == user.id))
    if like:
        db.delete(like); db.commit()
        return {"liked": False, "message": "Like removed"}
    db.add(models.Like(user_id=user.id, post_id=post_id)); db.commit()
    return {"liked": True, "message": "Post liked"}

@app.post("/posts/{post_id}/comments", response_model=schemas.CommentOut, status_code=201)
def add_comment(post_id: int, data: schemas.CommentIn, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    if not db.get(models.Post, post_id): raise HTTPException(404, "Post not found")
    if data.parent_id:
        parent = db.get(models.Comment, data.parent_id)
        if not parent or parent.post_id != post_id: raise HTTPException(400, "Invalid parent comment")
    comment = models.Comment(content=data.content, user_id=user.id, post_id=post_id, parent_id=data.parent_id)
    db.add(comment); db.commit(); db.refresh(comment)
    return {"id": comment.id, "content": comment.content, "user_id": user.id,
            "username": user.username, "post_id": post_id, "parent_id": comment.parent_id,
            "created_at": comment.created_at}

@app.get("/posts/{post_id}/comments", response_model=list[schemas.CommentOut])
def list_comments(post_id: int, db: Session = Depends(get_db)):
    if not db.get(models.Post, post_id): raise HTTPException(404, "Post not found")
    rows = db.execute(select(models.Comment, models.User.username)
                      .join(models.User, models.User.id == models.Comment.user_id)
                      .where(models.Comment.post_id == post_id)
                      .order_by(models.Comment.created_at)).all()
    return [{"id": c.id, "content": c.content, "user_id": c.user_id, "username": name,
             "post_id": c.post_id, "parent_id": c.parent_id, "created_at": c.created_at}
            for c, name in rows]

@app.post("/users/{target_id}/follow")
def toggle_follow(target_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    if target_id == user.id: raise HTTPException(400, "You cannot follow yourself")
    if not db.get(models.User, target_id): raise HTTPException(404, "User not found")
    follow = db.scalar(select(models.Follow).where(models.Follow.follower_id == user.id,
                                                   models.Follow.following_id == target_id))
    if follow:
        db.delete(follow); db.commit()
        return {"following": False}
    db.add(models.Follow(follower_id=user.id, following_id=target_id)); db.commit()
    return {"following": True}

@app.post("/posts/{post_id}/repost")
def toggle_repost(post_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    if not db.get(models.Post, post_id): raise HTTPException(404, "Post not found")
    existing = db.scalar(select(models.Repost).where(models.Repost.user_id == user.id,
                                                       models.Repost.post_id == post_id))
    if existing:
        db.delete(existing); db.commit()
        return {"reposted": False}
    db.add(models.Repost(user_id=user.id, post_id=post_id)); db.commit()
    return {"reposted": True}

@app.get("/health")
def health():
    return {"status": "ok"}
