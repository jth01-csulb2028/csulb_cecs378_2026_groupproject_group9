
from conftest import login, post
import sqlite3

def test_role_change_get_request(client):
    login(client, "admin1")
    thing = client.get("/admin/users/2/role", query_string={"role": "admin"},)
    assert thing.status_code == 405, "GET request permitted"


def test_role_change_put_request(client, app):
    assign_role = 'student'
    login(client, "admin1")
    response = client.post("/admin/users/2/role", query_string={"role": assign_role},)
    # response = post(client, "/admin/users", "/admin/users/2/role", {"role":"admin"},)
    assert response.status_code != 405, "PUT request rejected"
    with sqlite3.connect(app.config["DATABASE"]) as con:
        con.row_factory = sqlite3.Row
        new_role = con.execute(f"SELECT role FROM users WHERE id = 2").fetchone()
    assert new_role[0] == assign_role, "User is not desired role"
