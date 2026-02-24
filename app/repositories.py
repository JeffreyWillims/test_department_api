from typing import Sequence, Optional

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Department, Employee
from app.schemas import DepartmentCreate, EmployeeCreate


class DepartmentRepository:
    """
    Data Access Layer for Departments.
    Encapsulates raw SQL/ORM queries, keeping the Service layer clean.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: DepartmentCreate) -> Department:
        """
        Creates a new department.
        Uses flush() to generate the ID without committing the transaction immediately.
        """
        dept = Department(**data.model_dump())
        self.session.add(dept)
        await self.session.flush()
        # Refresh to get default values (created_at) from DB if needed,
        # or return the object attached to session.
        await self.session.refresh(dept)
        # Optional but good practice: loads server defaults like created_at
        return await self.get_with_relations(dept.id)
        # IMPORTANT: Eager load relationships before returning

    async def get_by_id(self, dept_id: int) -> Department | None:
        """Simple retrieval by ID."""
        query = select(Department).where(Department.id == dept_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_with_relations(self, dept_id: int) -> Department | None:
        """
        Retrieves a department with Eager Loading of children and employees.
        Uses 'selectinload' which is optimized for AsyncIO (avoids Cartesian product of joins).
        """
        query = select(Department).where(Department.id == dept_id).options(
            selectinload(Department.employees),
            selectinload(Department.children)
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_all(self, include_employees: bool = False) -> Sequence[Department]:
        """
        Fetches all departments.
        Conditionally loads employees to optimize performance.
        """
        query = select(Department)
        if include_employees:
            query = query.options(selectinload(Department.employees))

        result = await self.session.execute(query)
        return result.scalars().all()

    async def update(self, dept_id: int, values: dict) -> Department:
        """
        Updates fields using atomic UPDATE statement.
        Returning(Department) gives us the updated object in one round-trip.
        """
        query = (
            update(Department)
            .where(Department.id == dept_id)
            .values(**values)
            .returning(Department)
        )
        result = await self.session.execute(query)
        return result.scalar_one()

    async def delete(self, dept_id: int) -> None:
        """Deletes a department by ID."""
        query = delete(Department).where(Department.id == dept_id)
        await self.session.execute(query)

    async def get_ancestors_ids(self, dept_id: int) -> list[int]:
        """
        Advanced: Recursive CTE (Common Table Expression).
        Walks UP the tree from the given department to the root to find all parents.
        Used for Cycle Detection.
        """
        # 1. Anchor member: select the target node
        cte = select(Department.id, Department.parent_id).where(Department.id == dept_id).cte(name="ancestors",
                                                                                              recursive=True)

        # 2. Recursive member: join with departments to find parents
        # alias the departments table to avoid naming conflicts
        parent = select(Department.id, Department.parent_id).join(
            cte, Department.id == cte.c.parent_id
        )

        # 3. Combine anchor and recursive part
        recursive_cte = cte.union_all(parent)

        # 4. Final selection of IDs
        statement = select(recursive_cte.c.id)
        result = await self.session.execute(statement)

        return list(result.scalars().all())


class EmployeeRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: EmployeeCreate, dept_id: int) -> Employee:
        emp = Employee(**data.model_dump(), department_id=dept_id)
        self.session.add(emp)
        await self.session.flush()
        return emp

    async def bulk_update_department(self, old_dept_id: int, new_dept_id: int) -> None:
        """
        Moves all employees from one department to another in a single SQL query.
        O(1) complexity.
        """
        query = (
            update(Employee)
            .where(Employee.department_id == old_dept_id)
            .values(department_id=new_dept_id)
        )
        await self.session.execute(query)