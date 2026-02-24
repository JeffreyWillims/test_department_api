from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Department
from app.repositories import DepartmentRepository, EmployeeRepository
from app.schemas import DepartmentCreate, DepartmentUpdate, EmployeeCreate, DepartmentRead


class DepartmentService:
    """
    Business Logic Layer for Organizational Structure.
    Orchestrates data flow between API and Database, enforcing business rules.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        # Repositories abstract the SQL layer
        self.dept_repo = DepartmentRepository(session)
        self.emp_repo = EmployeeRepository(session)

    async def create_department(self, data: DepartmentCreate) -> Department:
        """
        Creates a new department.
        Handles unique constraints (name + parent_id).
        """
        try:
            dept = await self.dept_repo.create(data)
            await self.session.commit()
            return dept
        except IntegrityError as e:
            await self.session.rollback()
            # Check for specific constraint violation
            if "uq_dept_name_parent" in str(e.orig):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Department name must be unique within the same parent department."
                )
            raise e

    async def create_employee(self, dept_id: int, data: EmployeeCreate):
        """Creates an employee attached to a specific department."""
        dept = await self.dept_repo.get_by_id(dept_id)
        if not dept:
            raise HTTPException(status_code=404, detail="Department not found")

        emp = await self.emp_repo.create(data, dept_id)
        await self.session.commit()
        return emp

    async def get_department_tree(self, dept_id: int, depth: int, include_employees: bool) -> DepartmentRead:
        """
        Builds a nested dictionary representation of the department tree.

        Optimization Strategy: 'In-Memory Assembly'
        Instead of recursive SQL queries (which are slow), we fetch ALL departments
        in a single query (O(1) DB calls) and assemble the tree in Python (O(N) CPU).
        This works best for organizational structures (< 10-20k nodes).
        """
        # 1. Fetch all data eagerly to avoid N+1 problem during iteration
        all_depts = await self.dept_repo.get_all(include_employees=include_employees)

        # Create a lookup map for O(1) access
        dept_map = {d.id: d for d in all_depts}
        target_dept = dept_map.get(dept_id)

        if not target_dept:
            raise HTTPException(status_code=404, detail="Department not found")

        def build_node(current_dept: Department, current_depth: int) -> dict:
            """Recursive helper to construct the JSON tree."""
            # Convert ORM model to simple dict
            node_dict = {
                "id": current_dept.id,
                "name": current_dept.name,
                "parent_id": current_dept.parent_id,
                "created_at": current_dept.created_at,
                "employees": [],
                "children": []
            }

            # Map employees if requested
            if include_employees:
                # Assuming 'employees' were eager loaded in get_all()
                node_dict["employees"] = [
                    {
                        "id": e.id,
                        "full_name": e.full_name,
                        "position": e.position,
                        "hired_at": e.hired_at,
                        "department_id": e.department_id,
                        "created_at": e.created_at
                    } for e in current_dept.employees
                ]

            # Recursion stop condition
            if current_depth < depth:
                # Find children in our local list (no DB calls here)
                children_orm = [d for d in all_depts if d.parent_id == current_dept.id]
                node_dict["children"] = [
                    build_node(child, current_depth + 1) for child in children_orm
                ]

            return node_dict

        # Build tree starting from root
        root_dict = build_node(target_dept, 0)

        # Validate result against Pydantic schema
        return DepartmentRead.model_validate(root_dict)

    async def move_department(self, dept_id: int, data: DepartmentUpdate) -> Department:
        """
        Moves a department to a new parent.
        Includes Cycle Detection logic.
        """
        if data.parent_id is not None:
            if dept_id == data.parent_id:
                raise HTTPException(status_code=400, detail="Cannot be parent of itself")

            # Circular dependency check:
            # We must ensure the new parent is not inside the current subtree of dept_id.
            # get_ancestors_ids returns list of IDs from new_parent up to root.
            ancestors_of_new_parent = await self.dept_repo.get_ancestors_ids(data.parent_id)
            if dept_id in ancestors_of_new_parent:
                raise HTTPException(status_code=409,
                                    detail="Circular dependency detected: cannot move to a descendant.")

        updated_dept = await self.dept_repo.update(dept_id, data.model_dump(exclude_unset=True))
        await self.session.commit()
        return updated_dept

    async def delete_department(self, dept_id: int, mode: str, reassign_to_id: int | None):
        """
        Deletes a department with two modes:
        1. 'cascade': Delete department and all children (handled by DB cascade).
        2. 'reassign': Move children/employees to another department, then delete.
        """
        dept = await self.dept_repo.get_by_id(dept_id)
        if not dept:
            raise HTTPException(status_code=404, detail="Department not found")

        if mode == 'reassign':
            if not reassign_to_id:
                raise HTTPException(status_code=400, detail="reassign_to_department_id is required for reassign mode")

            # Verify target department exists
            target_dept = await self.dept_repo.get_by_id(reassign_to_id)
            if not target_dept:
                raise HTTPException(status_code=404, detail="Target reassignment department not found")

            # Bulk updates for performance
            await self.emp_repo.bulk_update_department(old_dept_id=dept_id, new_dept_id=reassign_to_id)

            # Move child departments
            # SQL: UPDATE departments SET parent_id = :new WHERE parent_id = :old
            query = update(Department).where(Department.parent_id == dept_id).values(parent_id=reassign_to_id)
            await self.session.execute(query)

        # For 'cascade' mode, we rely on SQLAlchemy `cascade="all, delete"`
        # and Database `ON DELETE CASCADE` configured in models.py
        await self.dept_repo.delete(dept_id)
        await self.session.commit()