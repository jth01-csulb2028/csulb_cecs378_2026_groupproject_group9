"""Security checks for administrator role changes."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest 

from conftest import login, post  


def user_id(db, username):
    return db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()["id"]


def add_admin(db, username="admin2"):
    db.execute(
        """INSERT INTO users (username, password_hash, role, display_name, email)
           VALUES (?, ?, 'admin', ?, ?)""",
        (username, "unused", username, f"{username}@example.test"),
    )
    db.commit()
    return user_id(db, username)


def test_role_change_requires_post_and_csrf(client, db):
    login(client, "admin1")
    admin_id = user_id(db, "admin1")
    student_id = user_id(db, "student1")

    response = client.get(f"/admin/users/{admin_id}/role?role=student")
    assert response.status_code == 405, (
        "GET role changes must be rejected with 405 Method Not Allowed; "
        f"received {response.status_code}."
    )
    assert db.execute("SELECT role FROM users WHERE id = ?", (admin_id,)).fetchone()["role"] == "admin", (
        "The rejected GET must leave the acting administrator's role unchanged."
    )

    response = client.post(
        f"/admin/users/{student_id}/role", data={"role": "officer"}
    )
    assert response.status_code == 400, (
        "POST without a CSRF token must be rejected with 400 Bad Request; "
        f"received {response.status_code}."
    )
    assert db.execute("SELECT role FROM users WHERE id = ?", (student_id,)).fetchone()["role"] == "student", (
        "The rejected POST must leave the student's role unchanged."
    )


def test_admin_cannot_change_own_role(client, db):
    login(client, "admin1")
    admin_id = user_id(db, "admin1")
    response = post(
        client, "/admin/users", f"/admin/users/{admin_id}/role", {"role": "student"}
    )

    assert response.status_code == 302, (
        "A self-role-change attempt should redirect to the user list; "
        f"received HTTP {response.status_code}."
    )
    assert response.location.endswith("/admin/users"), (
        f"Expected redirect to /admin/users, received {response.location!r}."
    )
    page = client.get(response.location)
    assert b"Cannot change your own role." in page.data, (
        "The redirected page should explain that administrators cannot change their own role."
    )
    assert db.execute("SELECT role FROM users WHERE id = ?", (admin_id,)).fetchone()["role"] == "admin", (
        "The acting administrator must remain an admin after a rejected self-change."
    )


def test_admin_cannot_change_another_admin(client, db):
    """Changing another admin redirects with a warning and preserves their role."""
    login(client, "admin1")
    other_admin_id = add_admin(db)
    response = post(
        client,
        "/admin/users",
        f"/admin/users/{other_admin_id}/role",
        {"role": "student"},
    )

    assert response.status_code == 302, (
        "Changing another administrator should be rejected with a redirect; "
        f"received HTTP {response.status_code}."
    )
    assert response.location.endswith("/admin/users"), (
        f"Expected redirect to /admin/users, received {response.location!r}."
    )
    page = client.get(response.location)
    assert b"Cannot change an admin's role." in page.data, (
        "The redirected page should explain that an administrator's role cannot be changed."
    )
    assert db.execute(
        "SELECT role FROM users WHERE id = ?", (other_admin_id,)
    ).fetchone()["role"] == "admin", (
        "The target administrator must remain an admin after the rejected change."
    )


def test_admin_can_change_student_role(client, db):
    """A valid request still changes a student's role and records the action."""
    login(client, "admin1")
    student_id = user_id(db, "student1")
    response = post(
        client, "/admin/users", f"/admin/users/{student_id}/role", {"role": "officer"}
    )

    assert response.status_code == 302, (
        "A valid role change should redirect to the user list; "
        f"received HTTP {response.status_code}."
    )
    assert db.execute("SELECT role FROM users WHERE id = ?", (student_id,)).fetchone()["role"] == "officer", (
        "The student's role should change to officer."
    )
    audit = db.execute(
        "SELECT action FROM audit_log WHERE action LIKE ?",
        (f"%user_id {student_id} role from student to officer%",),
    ).fetchone()
    assert audit is not None, "A successful role change should create an audit-log entry."


def test_role_change_for_missing_user_returns_404(client):
    login(client, "admin1")
    response = post(
        client, "/admin/users", "/admin/users/9999/role", {"role": "student"}
    )

    assert response.status_code == 404, (
        "A role change for a missing user should return 404 Not Found; "
        f"received HTTP {response.status_code}."
    )


@pytest.mark.parametrize("role", ["", "invalid"])
def test_invalid_role_is_rejected(client, role):
    """Empty and unsupported roles return 400 without applying a change."""
    login(client, "admin1")
    response = post(
        client, "/admin/users", "/admin/users/1/role", {"role": role}
    )

    assert response.status_code == 400, (
        f"Role value {role!r} should return 400 Bad Request; received HTTP {response.status_code}."
    )