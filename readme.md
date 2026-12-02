# CuevanaTV: API de películas y frontend

Aplicación académica con FastAPI, autenticación JWT, SQLAlchemy y una interfaz web en HTML, CSS y JavaScript.

## Estructura

- `main.py`: API, autenticación, CORS y rutas del catálogo.
- `user_jwt.py`: emisión y validación de tokens JWT.
- `db/database.py`: motor SQLAlchemy para SQLite local o PostgreSQL en la nube.
- `db/seed_movies.json`: nueve películas de ejemplo que se insertan cuando la base está vacía.
- `models/movie.py`: modelo ORM de la tabla de películas.
- `frontend/`: interfaz web con inicio de sesión y operaciones CRUD.
- `render.yaml`: Blueprint para desplegar API, frontend estático y PostgreSQL en Render.
- `requirements.txt`: dependencias de ejecución.

## Ejecutar localmente en Windows

Desde la carpeta del proyecto, en PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env` y configura un correo, una contraseña de prueba y una clave aleatoria de al menos 32 caracteres. Puedes generar la clave con:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

No subas `.env` a GitHub. La base local se crea en `db/movies.sqlite` y se excluye del repositorio; al iniciar una base vacía, la API carga los datos de `db/seed_movies.json`.

Inicia el backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 4000
```

En otra terminal, sirve el frontend:

```powershell
py -m http.server 5500 --directory frontend
```

Abre <http://localhost:5500>. La documentación de la API está en <http://127.0.0.1:4000/docs>.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

## Publicar en GitHub

El repositorio configurado para este proyecto es <https://github.com/eduardomendoza87/cuevanatv>. El archivo `.gitignore` excluye los entornos virtuales, secretos locales, cachés y la base de datos SQLite. La presentación del curso tampoco forma parte del código de la aplicación.

## Desplegar en Render

El archivo `render.yaml` define tres recursos:

1. `cuevanatv-api`: servicio web Python para FastAPI.
2. `cuevanatv-web`: sitio estático con la interfaz.
3. `cuevanatv-db`: PostgreSQL conectado al backend.

Para desplegar:

1. Inicia sesión en Render y crea un **Blueprint** desde el repositorio de GitHub `eduardomendoza87/cuevanatv`.
2. Autoriza a Render a acceder al repositorio privado y confirma los recursos descritos en `render.yaml`.
3. Cuando Render solicite los valores privados, configura `APP_EMAIL` y `APP_PASSWORD` para el inicio de sesión. Render genera `JWT_SECRET` automáticamente.
4. Espera a que se desplieguen los tres recursos y abre `/docs` en la URL pública del servicio `cuevanatv-api`.
5. Abre el sitio `cuevanatv-web` e inicia sesión con el correo y la contraseña definidos para el servicio.

El frontend se configura durante el build con `BACKEND_URL`. La API permite CORS para el frontend de Render y para `localhost:5500` en desarrollo. Si Render asigna un subdominio distinto, actualiza `BACKEND_URL` en el sitio estático y `CORS_ORIGINS` en la API con los dominios reales, incluyendo `https://`.

### Limitaciones del plan gratuito

Los servicios web gratuitos de Render pueden tardar alrededor de un minuto en reactivarse después de un periodo sin tráfico. Las bases Render PostgreSQL gratuitas vencen a los 30 días; antes de esa fecha, migra o actualiza la base si necesitas conservar los datos. No uses el plan gratuito para información de producción.

## Rutas principales

| Método | Ruta | Acceso |
| --- | --- | --- |
| `POST` | `/login` | Público; devuelve un JWT |
| `GET` | `/movies` | Requiere JWT |
| `GET` | `/movies/{movie_id}` | Requiere JWT |
| `GET` | `/movies/?category=Drama` | Requiere JWT |
| `POST` | `/movies` | Requiere JWT |
| `PUT` | `/movies/{movie_id}` | Requiere JWT |
| `DELETE` | `/movies/{movie_id}` | Requiere JWT |
| `GET` | `/health` | Público; verificación de servicio |

El frontend guarda el token solo durante la sesión de la pestaña, lo envía en el encabezado `Authorization: Bearer ...` y lo descarta al cerrar sesión.
