from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Task
from app.schemas import TaskCreate, TaskPriority, TaskStatus, TaskUpdate

def create_task(db: Session, task_in: TaskCreate) -> Task:
    task = Task(
        title=task_in.title,
        description=task_in.description,
        assignee=task_in.assignee,
        project=task_in.project,
        status=task_in.status.value,
        priority=task_in.priority.value,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

def get_task(db: Session, task_id: int) -> Optional[Task]:
    return db.get(Task, task_id)

def list_tasks(db: Session, status: Optional[str] = None, priority: Optional[str] = None, assignee: Optional[str] = None, project: Optional[str] = None) -> list[Task]:
    stmt = select(Task)
    if status:
        stmt = stmt.where(Task.status == status)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    if assignee:
        stmt = stmt.where(Task.assignee == assignee)
    if project:
        stmt = stmt.where(Task.project == project)
    stmt = stmt.order_by(Task.id.desc())
    return db.scalars(stmt).all()

def update_task(db: Session, task: Task, task_in: TaskUpdate) -> Task:
    data = task_in.model_dump(exclude_unset=True)
    for key, value in data.items():
        if key in ("status", "priority") and value is not None:
            value = value.value if hasattr(value, "value") else value
        setattr(task, key, value)
    db.commit()
    db.refresh(task)
    return task

def assign_task(db: Session, task: Task, assignee: Optional[str]) -> Task:
    task.assignee = assignee
    db.commit()
    db.refresh(task)
    return task

def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()

def get_project_summary(db: Session, project: Optional[str] = None) -> dict:
    stmt = select(Task)
    if project:
        stmt = stmt.where(Task.project == project)
    tasks = db.scalars(stmt).all()
    by_status = {s.value: 0 for s in TaskStatus}
    by_priority = {p.value: 0 for p in TaskPriority}
    by_assignee: dict[str, int] = {}
    for task in tasks:
        by_status[task.status] = by_status.get(task.status, 0) + 1
        by_priority[task.priority] = by_priority.get(task.priority, 0) + 1
        owner = (task.assignee or "").strip() or "Unassigned"
        by_assignee[owner] = by_assignee.get(owner, 0) + 1
    total_tasks = len(tasks)
    completed = by_status[TaskStatus.COMPLETED.value]
    completion_rate = round((completed / total_tasks) * 100, 2) if total_tasks > 0 else 0.0
    return {
        "project": project,
        "total_tasks": total_tasks,
        "by_status": by_status,
        "by_priority": by_priority,
        "by_assignee": by_assignee,
        "completion_rate": completion_rate,
    }
