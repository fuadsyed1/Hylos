from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi import UploadFile, File
from pydantic import BaseModel
from auth.auth_service import create_user, login_user
from database.schema import create_tables
from projects.project_service import create_project, get_projects_by_user
from datasets.dataset_service import (
    register_dataset,
    get_datasets_by_project,
)


app = FastAPI(title="Hylos Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SignupRequest(BaseModel):
    username: str
    email: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class ProjectCreateRequest(BaseModel):
    user_id: int
    name: str

class DatasetListRequest(BaseModel):
    project_id: int
    user_id: int

class HylosGenerateRequest(BaseModel):
    query: str


@app.on_event("startup")
def startup():
    create_tables()


@app.get("/")
def health_check():
    return {"message": "Hylos backend is running"}


@app.post("/signup")
def signup(request: SignupRequest):
    return create_user(request.username, request.email, request.password)


@app.post("/login")
def login(request: LoginRequest):
    return login_user(request.username, request.password)


@app.get("/projects/{user_id}")
def list_projects(user_id: int):
    return {
        "success": True,
        "projects": get_projects_by_user(user_id),
    }


@app.post("/projects")
def create_project_route(request: ProjectCreateRequest):
    return create_project(request.user_id, request.name)


@app.get("/datasets/{project_id}/{user_id}")
def list_datasets(project_id: int, user_id: int):
    return get_datasets_by_project(project_id, user_id)


@app.post("/datasets/upload")
async def upload_dataset(
    project_id: int = Form(...),
    user_id: int = Form(...),
    file: UploadFile = File(...),
):
    temp_path = f"storage/{file.filename}"

    with open(temp_path, "wb") as buffer:
        buffer.write(await file.read())

    return register_dataset(project_id, user_id, temp_path)


@app.post("/hylos/generate")
def generate_hylos(request: HylosGenerateRequest):
    return {
        "hylos_query": f'FIND design IN design_space WHERE intent = "{request.query}"'
    }