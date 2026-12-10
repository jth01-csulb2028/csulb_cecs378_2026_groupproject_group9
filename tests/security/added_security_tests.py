
from conftest import login, post
import sqlite3
import re
import io


############### U1 - Admin Role Change GET Tests ###############

def _get_user_role(target_id, app):
    with sqlite3.connect(app.config["DATABASE"]) as con:
        con.row_factory = sqlite3.Row
        return con.execute("SELECT role FROM users WHERE id = ?", (target_id,)).fetchone()[0]

def test_admin_role_change_get_request(client):
    login(client, "admin1")
    thing = client.get("/admin/users/2/role")
    assert thing.status_code == 405, "GET request permitted"

def test_admin_role_change_can_send_put_request(client):
    login(client, "admin1")
    assert client.post("/admin/users/2/role", data={"role": "admin"}).status_code != 405, "PUT request denied"

def test_admin_role_change_fake_csrf_token(client):
    login(client, "admin1")
    response = client.post("/admin/users/2/role", data={"role": 'admin', "csrf_token": 'fake'},)
    assert response.status_code != 405, "PUT request denied"
    assert response.status_code == 400, "Fake CSRF token accepted by request"

def test_admin_role_change_changes_role(client, app):
    target_assign_role = 'admin'
    target_user_id = 2

    target_old_role = _get_user_role(target_user_id, app)
    
    if target_assign_role == target_old_role: target_assign_role = 'officer'

    login(client, "admin1")
    # get CSRF token for test
    try:
        page = client.get("/admin/users")
        match = re.search(
            r'name="csrf_token"[^>]*value="([^"]+)"',
            page.get_data(as_text=True),
        )
    except:
        assert False, "No CSRF token found on the admin users page"

    response = client.post(f"/admin/users/{target_user_id}/role", data={"role": target_assign_role, "csrf_token": match.group(1)},)
    assert response.status_code != 405, "PUT request denied"
    assert response.status_code == 302, "Role change request failed"

    target_new_role = _get_user_role(target_user_id, app)
    assert target_new_role == target_assign_role, "Role was not changed after request"

    # Add old role back
    client.post(f"/admin/users/{target_user_id}/role", data={"role": target_old_role, "csrf_token": match.group(1)},)

############### U2 - Unused Audit Logs ###############

def test_audit_logs_are_recorded(client, db, app):
    log_count = 0
    with sqlite3.connect(app.config["DATABASE"]) as con:
        con.row_factory = sqlite3.Row
        temp = con.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        log_count += temp

    def count_logs(counter, datab):
        return datab.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0] == counter

    # Test edit club desc.
    login(client, "officer1")
    post(client, "/clubs/1", "/clubs/1/description", {"description": "Meetings on Thursdays."})
    log_count += 1
    assert count_logs(log_count, con), "Editing club description was not logged"    

    # Test document upload logged
    post(client,"/clubs/1","/clubs/1/upload",{"document": (io.BytesIO(b"a"), "a.txt")},content_type="multipart/form-data",)
    log_count += 1
    assert count_logs(log_count, con), "Document upload was not logged"

    # Test user edited profile
    post(client, "/profile", "/profile", {"display_name": "Updated Student", "email": "updated@example.test"})
    log_count += 1
    assert count_logs(log_count, con), "User profile edit was not logged"

    # Test admin changes role
    test_admin_role_change_changes_role(client, app)
    log_count += 2
    assert count_logs(log_count, con), "Admin role change was not logged"

    # Test admin export
    login(client, "admin1")
    client.get("/admin/export")
    log_count += 1
    assert count_logs(log_count, con), "Admin export was not logged"

############### U3 - HTTP Cookie Test ###############

def test_session_cookie_httponly(client):
    with client.session_transaction() as session:
        session["user_id"] = 1

    cookie = client.get_cookie("session")

    assert cookie is not None
    assert cookie.http_only, "Session cookie is missing HttpOnly"
