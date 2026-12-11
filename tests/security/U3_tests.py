def test_session_cookie_httponly(client):
    with client.session_transaction() as session:
        session["user_id"] = 1

    cookie = client.get_cookie("session")

    assert cookie is not None
    assert cookie.http_only, "Session cookie is missing HttpOnly"
