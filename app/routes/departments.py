from typing import Literal

from fastapi import APIRouter, Depends, Query, Path, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    EmployeeCreate,
    EmployeeRead
)
from app.services import DepartmentService

# We remove 'prefix' and 'tags' here because they are defined in main.py.
# This keeps the router reusable and avoids "/departments/departments" URL duplication.
router = APIRouter()


@router.post("/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
async def create_department(
    data: DepartmentCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new department.
    """
    service = DepartmentService(db)
    return await service.create_department(data)


@router.post("/{dept_id}/employees/", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
async def create_employee(
    data: EmployeeCreate,
    dept_id: int = Path(..., description="The ID of the department to assign the employee to"),
    db: AsyncSession = Depends(get_db)
):
    """
    Add an employee to a specific department.
    """
    service = DepartmentService(db)
    return await service.create_employee(dept_id, data)


@router.get("/{dept_id}", response_model=DepartmentRead)
async def get_department(
    dept_id: int = Path(..., description="Target Department ID"),
    depth: int = Query(1, ge=1, le=5, description="Depth of recursion for children departments"),
    include_employees: bool = Query(True, description="Include employees list in response"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get department details with optional recursive tree structure.
    """
    service = DepartmentService(db)
    return await service.get_department_tree(dept_id, depth, include_employees)


@router.patch("/{dept_id}", response_model=DepartmentRead)
async def update_department(
    data: DepartmentUpdate,
    dept_id: int = Path(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Update department info or move it to another parent (with cycle detection).
    """
    service = DepartmentService(db)
    return await service.move_department(dept_id, data)


@router.delete("/{dept_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    dept_id: int = Path(...),
    mode: Literal['cascade', 'reassign'] = Query(..., description="Deletion strategy"),
    reassign_to_department_id: int | None = Query(None, description="Required if mode is 'reassign'"),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a department.
    - **cascade**: Deletes the department and all its sub-departments/employees.
    - **reassign**: Moves employees and sub-departments to `reassign_to_department_id` before deletion.
    """
    # Simple validation at Router level before hitting Service/DB
    if mode == 'reassign' and reassign_to_department_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reassign_to_department_id is required when mode is 'reassign'"
        )

    service = DepartmentService(db)
    await service.delete_department(dept_id, mode, reassign_to_department_id)