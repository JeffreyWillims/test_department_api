from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import (
    Integer,
    String,
    ForeignKey,
    DateTime,
    func,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Department(Base):
    """
    Represents an organizational unit in a hierarchical structure (Adjacency List Pattern).
    """
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)

    # Self-referential Foreign Key
    # ondelete="CASCADE" ensures that if a parent is deleted in DB, children are also deleted.
    parent_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    # 1. Parent relationship (Many-to-One)
    # remote_side=[id] is REQUIRED for self-referential relationships so SQLAlchemy
    # knows that 'id' is the target of 'parent_id'.
    parent: Mapped[Optional["Department"]] = relationship(
        "Department",
        remote_side=[id],
        back_populates="children"
    )

    # 2. Children relationship (One-to-Many)
    # cascade="all, delete-orphan": Python-side cascade (session based).
    # passive_deletes=True: Performance optimization. Tells SQLAlchemy to let
    # the DB handle deletion via ON DELETE CASCADE constraint, avoiding SELECTs before DELETE.
    children: Mapped[List["Department"]] = relationship(
        "Department",
        back_populates="parent",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    # Relationship to Employees
    employees: Mapped[List["Employee"]] = relationship(
        "Employee",
        back_populates="department",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    # Constraint: Name must be unique within the same parent department
    __table_args__ = (
        UniqueConstraint('name', 'parent_id', name='uq_dept_name_parent'),
    )

    def __repr__(self) -> str:
        return f"<Department(id={self.id}, name='{self.name}', parent_id={self.parent_id})>"


class Employee(Base):
    """
    Represents a worker assigned to a specific department.
    """
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Validation logic usually lives in Pydantic schemas, but DB constraints are the final guard.
    full_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    position: Mapped[str] = mapped_column(String(200), nullable=False)

    hired_at: Mapped[Optional[date]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    department_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Back reference to Department
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="employees"
    )

    def __repr__(self) -> str:
        return f"<Employee(id={self.id}, full_name='{self.full_name}')>"