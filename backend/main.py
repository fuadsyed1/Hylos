import os
import time

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from auth.auth_service import create_user, login_user
from auth.development_user_service import get_default_user
from conversations.message_service import get_messages, save_message
from database.schema import create_tables
from projects.project_service import create_project, get_projects_by_user
from datasets.dataset_service import (
    get_datasets_by_project,
    get_single_dataset_by_project,
    register_dataset,
)
from syntax.conversion_service import convert_query
from syntax.nl_converter import NLConversionError
from pipeline.hylos_pipeline import run_hylos_pipeline
from outputs.output_service import get_outputs_by_project, save_output
from execution.csv_executor import CSVExecutionError, execute_hylos_query


app = FastAPI(title="Hylos Backend")

DEFAULT_CORS_ALLOWED_ORIGINS = (
    "http://127.0.0.1:5174,"
    "http://localhost:5174,"
    "http://127.0.0.1:5173,"
    "http://localhost:5173"
)
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", DEFAULT_CORS_ALLOWED_ORIGINS).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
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
    name: str


class HylosGenerateRequest(BaseModel):
    query: str
    project_id: int


@app.on_event("startup")
def startup():
    create_tables()
    get_default_user()


@app.get("/")
def health_check():
    return {"message": "Hylos backend is running"}


@app.post("/signup")
def signup(request: SignupRequest):
    return create_user(request.username, request.email, request.password)


@app.post("/login")
def login(request: LoginRequest):
    return login_user(request.username, request.password)


@app.get("/projects")
def list_projects():
    user = get_default_user()
    return {
        "success": True,
        "projects": get_projects_by_user(user["id"]),
    }


@app.post("/projects")
def create_project_route(request: ProjectCreateRequest):
    return create_project(get_default_user()["id"], request.name)


@app.get("/datasets/{project_id}")
def list_datasets(project_id: int):
    return get_datasets_by_project(project_id, get_default_user()["id"])


@app.get("/conversation/{project_id}/messages")
def load_conversation(project_id: int):
    return get_messages(project_id, get_default_user()["id"])


@app.get("/outputs/{project_id}")
def list_outputs(project_id: int):
    return get_outputs_by_project(project_id, get_default_user()["id"])


@app.post("/datasets/upload")
async def upload_dataset(
    project_id: int = Form(...),
    file: UploadFile = File(...),
):
    temp_path = f"storage/{file.filename}"

    with open(temp_path, "wb") as buffer:
        buffer.write(await file.read())

    return register_dataset(project_id, get_default_user()["id"], temp_path)


@app.post("/hylos/generate")
def generate_hylos(request: HylosGenerateRequest):
    user_id = get_default_user()["id"]
    user_result = save_message(
        request.project_id,
        user_id,
        "user",
        request.query.strip(),
        "natural_language",
    )
    if not user_result["success"]:
        return user_result

    user_message = user_result["message"]

    def fail(error_text, conversion_source="failed"):
        assistant_result = save_message(
            request.project_id,
            user_id,
            "assistant",
            error_text,
            "error",
        )
        messages = [user_message]
        if assistant_result["success"]:
            messages.append(assistant_result["message"])
        return {
            "success": False,
            "error": error_text,
            "messages": messages,
            "conversion_source": conversion_source,
        }

    dataset_result = get_single_dataset_by_project(
        request.project_id,
        user_id,
    )

    if not dataset_result["success"]:
        return fail(dataset_result["error"])

    schema = dataset_result["dataset"]["schema_json"]
    available_fields = [column["name"] for column in schema["columns"]]

    try:
        conversion = convert_query(request.query, schema)
    except NLConversionError as error:
        return fail(str(error))

    parsed = conversion.parsed

    result = run_hylos_pipeline(
        parsed["rule"],
        parsed["slots"],
        available_fields,
    )

    if not result["success"]:
        return fail(
            "Semantic validation failed: "
            + "; ".join(result["validation"].errors),
            conversion.source,
        )

    try:
        execution = execute_hylos_query(result["query"], dataset_result["dataset"])
    except CSVExecutionError as error:
        return fail(f"Hylos execution failed: {error}", conversion.source)

    output_name = f"hylos_query_{int(time.time())}"

    saved_output = save_output(
        request.project_id,
        user_id,
        output_name,
        {
            "hylos_query": result["hylos"],
            "result": execution,
        },
    )

    if not saved_output.get("success"):
        return fail("Output persistence failed", conversion.source)

    assistant_result = save_message(
        request.project_id,
        user_id,
        "assistant",
        result["hylos"],
        "hylos_query",
        output_id=saved_output["output"]["id"],
    )
    if not assistant_result["success"]:
        return {
            "success": False,
            "error": assistant_result["error"],
            "messages": [user_message],
        }

    return {
        "success": True,
        "hylos_query": result["hylos"],
        "output": saved_output.get("output"),
        "execution": execution,
        "result": execution,
        "messages": [user_message, assistant_result["message"]],
        "conversion_source": conversion.source,
    }
