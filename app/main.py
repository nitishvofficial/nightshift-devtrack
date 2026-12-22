from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.database import Base, engine, get_db
from app.schemas import (
    ProjectSummary,
    TaskAssign,
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="DevTrack API", version="0.1.0", lifespan=lifespan)


def _get_task_or_404(db: Session, task_id: int):
    task = crud.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task_in: TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db, task_in)


@app.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    task_status: Optional[TaskStatus] = Query(default=None, alias="status"),
    priority: Optional[TaskPriority] = Query(default=None),
    assignee: Optional[str] = Query(default=None),
    project: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return crud.list_tasks(
        db,
        status=task_status.value if task_status else None,
        priority=priority.value if priority else None,
        assignee=assignee,
        project=project,
    )


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    return _get_task_or_404(db, task_id)


@app.put("/tasks/{task_id}", response_model=TaskResponse)
def replace_task(task_id: int, task_in: TaskUpdate, db: Session = Depends(get_db)):
    task = _get_task_or_404(db, task_id)
    return crud.update_task(db, task, task_in)


@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def patch_task(task_id: int, task_in: TaskUpdate, db: Session = Depends(get_db)):
    task = _get_task_or_404(db, task_id)
    return crud.update_task(db, task, task_in)


@app.patch("/tasks/{task_id}/assign", response_model=TaskResponse)
def assign_task(task_id: int, task_assign: TaskAssign, db: Session = Depends(get_db)):
    task = _get_task_or_404(db, task_id)
    return crud.assign_task(db, task, task_assign.assignee)


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> Response:
    task = _get_task_or_404(db, task_id)
    crud.delete_task(db, task)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/summary", response_model=ProjectSummary)
def project_summary(
    project: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return crud.get_project_summary(db, project=project)
