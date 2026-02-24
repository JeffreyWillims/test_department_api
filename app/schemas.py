from datetime import date, datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field


# --- Employee Schemas ---

class EmployeeBase(BaseModel):
    """
    Shared properties for Employee models.
    str_strip_whitespace=True automatically trims leading/trailing spaces (Sanitization).
    """
    full_name: str = Field(..., min_length=1, max_length=200, description="Full name of the employee")
    position: str = Field(..., min_length=1, max_length=200, description="Job title")
    hired_at: date | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class EmployeeCreate(EmployeeBase):
    """Payload for creating a new employee."""
    pass


class EmployeeRead(EmployeeBase):
    """Response model for returning employee data."""
    id: int
    department_id: int
    created_at: datetime

    # from_attributes=True allows Pydantic to read data directly from SQLAlchemy models
    model_config = ConfigDict(from_attributes=True)


# --- Department Schemas ---

class DepartmentBase(BaseModel):
    """Shared properties for Department models."""
    name: str = Field(..., min_length=1, max_length=200, description="Unique name of the department")
    parent_id: int | None = Field(default=None, description="ID of the parent department (if any)")

    model_config = ConfigDict(str_strip_whitespace=True)


class DepartmentCreate(DepartmentBase):
    """Payload for creating a new department."""
    pass


class DepartmentUpdate(BaseModel):
    """
    Payload for updating a department.
    All fields are optional because PATCH allows partial updates.
    """
    name: str | None = Field(None, min_length=1, max_length=200)
    parent_id: int | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class DepartmentRead(DepartmentBase):
    """
    Response model for department with recursive structure.
    """
    id: int
    created_at: datetime

    # Recursive definition: A department contains a list of its own type.
    # We use a string forward reference "DepartmentRead" here.
    children: List["DepartmentRead"] = Field(default_factory=list)
    employees: List[EmployeeRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# --- CRITICAL FOR RECURSION ---
# This is required for Pydantic to resolve the ForwardRef "DepartmentRead" inside itself.
# Without this, complex nested validations might fail or crash.
DepartmentRead.model_rebuild()