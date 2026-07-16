import time

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from auth.auth_service import create_user, login_user
from database.schema import create_tables
from projects.project_service import create_project, get_projects_by_user
from datasets.dataset_service import register_dataset, get_datasets_by_project
from syntax.nl_converter import convert_nl_to_hylos_input
from pipeline.hylos_pipeline import run_hylos_pipeline
from outputs.output_service import save_output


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


class HylosGenerateRequest(BaseModel):
    query: str
    project_id: int
    user_id: int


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
    parsed = convert_nl_to_hylos_input(request.query)

    if not parsed:
        return {
            "success": False,
            "error": "Unable to parse query",
        }

    result = run_hylos_pipeline(
        parsed["rule"],
        parsed["slots"],
        parsed["available_fields"],
    )

    if not result["success"]:
        return {
            "success": False,
            "errors": result["validation"].errors,
        }

    output_name = f"hylos_query_{int(time.time())}"

    saved_output = save_output(
        request.project_id,
        request.user_id,
        output_name,
        [{"hylos_query": result["hylos"]}],
    )

    return {
        "success": True,
        "hylos_query": result["hylos"],
        "output": saved_output.get("output"),
    }