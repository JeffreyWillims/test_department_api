import pytest
from httpx import AsyncClient
from fastapi import status

from app.repositories import EmployeeRepository
from app.schemas import EmployeeCreate

# Mark all tests in this module as async
pytestmark = pytest.mark.asyncio


async def test_create_and_get_tree(client: AsyncClient):
    """
    Scenario:
    1. Create a Root department.
    2. Create a Child department.
    3. Fetch the Root and verify it contains the Child.
    """
    # 1. Create Root
    resp = await client.post("/departments/", json={"name": "Root"})
    assert resp.status_code == status.HTTP_201_CREATED
    root_id = resp.json()["id"]

    # 2. Create Child
    resp = await client.post("/departments/", json={"name": "Child", "parent_id": root_id})
    assert resp.status_code == status.HTTP_201_CREATED
    child_id = resp.json()["id"]

    # 3. Get Tree (Request specifically the Root ID)
    # Default query params: depth=1, include_employees=True
    resp = await client.get(f"/departments/{root_id}")
    assert resp.status_code == status.HTTP_200_OK
    root_node = resp.json()

    # Verify structure
    assert root_node["id"] == root_id
    assert len(root_node["children"]) == 1
    assert root_node["children"][0]["id"] == child_id


async def test_cycle_detection(client: AsyncClient):
    """
    Scenario: Prevent Circular Dependency.
    A -> B -> C. Try to move A inside C. Should fail.
    """
    # Setup: A -> B -> C
    r1 = await client.post("/departments/", json={"name": "A"})
    a_id = r1.json()["id"]

    r2 = await client.post("/departments/", json={"name": "B", "parent_id": a_id})
    b_id = r2.json()["id"]

    r3 = await client.post("/departments/", json={"name": "C", "parent_id": b_id})
    c_id = r3.json()["id"]

    # Attempt to make A a child of C (Cycle)
    resp = await client.patch(f"/departments/{a_id}", json={"parent_id": c_id})

    assert resp.status_code == status.HTTP_409_CONFLICT
    assert "Circular dependency" in resp.json()["detail"]


async def test_delete_reassign_logic(client: AsyncClient, db_session):
    """
    Scenario: Delete a department but move its employees to another one.
    """
    # 1. Create structure: Parent -> DeleteMe
    r1 = await client.post("/departments/", json={"name": "ParentDept"})
    p_id = r1.json()["id"]

    r2 = await client.post("/departments/", json={"name": "DeleteMe", "parent_id": p_id})
    d_id = r2.json()["id"]

    # 2. Create an employee in 'DeleteMe'
    # We use Repository directly to speed up setup (Gray Box Testing)
    repo = EmployeeRepository(db_session)
    emp_data = EmployeeCreate(full_name="John Doe", position="Dev")
    emp = await repo.create(emp_data, d_id)
    emp_id = emp.id

    # 3. Delete 'DeleteMe' with reassign mode
    resp = await client.delete(
        f"/departments/{d_id}",
        params={"mode": "reassign", "reassign_to_department_id": p_id}
    )
    assert resp.status_code == status.HTTP_204_NO_CONTENT

    # 4. Verify employee was moved
    # Refresh the object from DB to see new state
    await db_session.refresh(emp)
    assert emp.department_id == p_id