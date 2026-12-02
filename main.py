import json
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path as PathParam, Query
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pydantic import BaseModel, Field
from sqlalchemy import select

from settings import APP_EMAIL, APP_PASSWORD, CORS_ORIGINS, JWT_SECRET
from db.database import Base, SessionLocal, engine
from models.movie import Movie as MovieModel
from user_jwt import create_token, validate_token


if not APP_EMAIL or not APP_PASSWORD:
    raise RuntimeError("Configure APP_EMAIL and APP_PASSWORD in the environment.")
if len(JWT_SECRET.encode("utf-8")) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 bytes.")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


app = FastAPI(
    title="CuevanaTV API",
    description="API de catálogo de películas con autenticación JWT.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

bearer_scheme = HTTPBearer()


class Movie(BaseModel):
    title: str = Field(min_length=5, max_length=60)
    overview: str = Field(min_length=15, max_length=60)
    year: int = Field(ge=1888, le=2100)
    rating: float = Field(ge=1, le=10)
    category: str = Field(min_length=3, max_length=15)


class User(BaseModel):
    email: str
    password: str


def seed_database() -> None:
    with SessionLocal() as db:
        if db.scalar(select(MovieModel.id).limit(1)) is not None:
            return

        seed_file = Path(__file__).parent / "db" / "seed_movies.json"
        movies = json.loads(seed_file.read_text(encoding="utf-8"))
        db.add_all(MovieModel(**movie) for movie in movies)
        db.commit()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> str:
    try:
        payload = validate_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=401,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    email = payload.get("sub")
    if not email or not secrets.compare_digest(email, APP_EMAIL):
        raise HTTPException(status_code=401, detail="Token inválido")
    return email


AuthenticatedUser = Annotated[str, Depends(get_current_user)]


@app.get("/", tags=["inicio"], response_class=HTMLResponse)
def read_root():
    return HTMLResponse(
        '<h2>CuevanaTV API</h2><p>Documentación: <a href="/docs">/docs</a></p>'
    )


@app.get("/health", tags=["inicio"])
def health_check():
    with SessionLocal() as db:
        db.execute(select(1))
    return {"status": "ok"}


@app.post("/login", tags=["authentication"])
def login(user: User):
    valid_email = secrets.compare_digest(user.email.strip().lower(), APP_EMAIL.lower())
    valid_password = secrets.compare_digest(user.password, APP_PASSWORD)
    if not valid_email or not valid_password:
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    return {"token": create_token(APP_EMAIL)}


@app.get(
    "/movies",
    tags=["Movies"],
    dependencies=[Depends(get_current_user)],
)
def get_movies():
    with SessionLocal() as db:
        data = db.scalars(select(MovieModel).order_by(MovieModel.id)).all()
        return JSONResponse(content=jsonable_encoder(data))


@app.get("/movies/{movie_id}", tags=["Movies"])
def get_movie(
    _: AuthenticatedUser,
    movie_id: int = PathParam(ge=1),
):
    with SessionLocal() as db:
        movie = db.get(MovieModel, movie_id)
        if movie is None:
            return []
        return JSONResponse(content=jsonable_encoder(movie))


@app.get("/movies/", tags=["Movies"])
def get_movies_by_category(
    _: AuthenticatedUser,
    category: Annotated[str, Query(min_length=3, max_length=15)],
):
    with SessionLocal() as db:
        data = db.scalars(
            select(MovieModel)
            .where(MovieModel.category == category)
            .order_by(MovieModel.id)
        ).all()
        return JSONResponse(content=jsonable_encoder(data))


@app.post("/movies", tags=["Movies"], status_code=201)
def create_movie(_: AuthenticatedUser, movie: Movie):
    with SessionLocal() as db:
        new_movie = MovieModel(**movie.model_dump())
        db.add(new_movie)
        db.commit()
        db.refresh(new_movie)
        return JSONResponse(
            status_code=201,
            content={
                "message": "Se ha cargado una nueva película",
                "movie": jsonable_encoder(new_movie),
            },
        )


@app.put("/movies/{movie_id}", tags=["Movies"])
def update_movie(
    _: AuthenticatedUser,
    movie: Movie,
    movie_id: int = PathParam(ge=1),
):
    with SessionLocal() as db:
        existing_movie = db.get(MovieModel, movie_id)
        if existing_movie is None:
            raise HTTPException(status_code=404, detail="No se encontró la película")

        for field, value in movie.model_dump().items():
            setattr(existing_movie, field, value)
        db.commit()
        return {"message": "Se ha modificado la película"}


@app.delete("/movies/{movie_id}", tags=["Movies"])
def delete_movie(_: AuthenticatedUser, movie_id: int = PathParam(ge=1)):
    with SessionLocal() as db:
        movie = db.get(MovieModel, movie_id)
        if movie is None:
            raise HTTPException(status_code=404, detail="No se encontró la película")
        db.delete(movie)
        db.commit()
        return {"message": "Se ha eliminado la película"}
