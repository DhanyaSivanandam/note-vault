
def create_note(client, headers, title="Test Note"):
    response = client.post(
        "/notes",
        json={
            "title": title,
            "content": "This is a test note",
            "is_pinned": False,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_delete_note_moves_note_to_trash(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    response = client.delete(f"/notes/{note['id']}", headers=headers)

    assert response.status_code == 204

    trash_response = client.get("/notes/trash", headers=headers)

    assert trash_response.status_code == 200
    assert len(trash_response.json()) == 1
    assert trash_response.json()[0]["id"] == note["id"]
    assert trash_response.json()[0]["deleted_at"] is not None


def test_active_notes_do_not_include_deleted_notes(client, auth_headers):
    headers = auth_headers()

    active_note = create_note(client, headers, "Active Note")
    deleted_note = create_note(client, headers, "Deleted Note")

    client.delete(f"/notes/{deleted_note['id']}", headers=headers)

    response = client.get("/notes", headers=headers)

    assert response.status_code == 200

    note_ids = [note["id"] for note in response.json()]

    assert active_note["id"] in note_ids
    assert deleted_note["id"] not in note_ids


def test_deleted_note_cannot_be_retrieved(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    response = client.get(f"/notes/{note['id']}", headers=headers)

    assert response.status_code == 404


def test_restore_deleted_note(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    response = client.post(
        f"/notes/{note['id']}/restore",
        headers=headers,
    )

    assert response.status_code == 200

    active_response = client.get(
        f"/notes/{note['id']}",
        headers=headers,
    )

    assert active_response.status_code == 200


def test_restoring_active_note_returns_409(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    response = client.post(
        f"/notes/{note['id']}/restore",
        headers=headers,
    )

    assert response.status_code == 409


def test_permanent_delete_active_note_returns_409(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=headers,
    )

    assert response.status_code == 409


def test_permanent_delete_trashed_note(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=headers,
    )

    assert response.status_code == 204

    trash_response = client.get("/notes/trash", headers=headers)

    assert trash_response.status_code == 200
    assert len(trash_response.json()) == 0


def test_user_cannot_access_another_users_note(client, auth_headers):
    user_one_headers = auth_headers("user1@example.com")
    note = create_note(client, user_one_headers)

    user_two_headers = auth_headers("user2@example.com")

    response = client.get(
        f"/notes/{note['id']}",
        headers=user_two_headers,
    )

    assert response.status_code == 404


def test_user_cannot_restore_another_users_note(client, auth_headers):
    user_one_headers = auth_headers("user1@example.com")
    note = create_note(client, user_one_headers)

    client.delete(f"/notes/{note['id']}", headers=user_one_headers)

    user_two_headers = auth_headers("user2@example.com")

    response = client.post(
        f"/notes/{note['id']}/restore",
        headers=user_two_headers,
    )

    assert response.status_code == 404


def test_empty_trash_deletes_only_current_users_trashed_notes(
    client,
    auth_headers,
):
    user_one_headers = auth_headers("user1@example.com")
    note_one = create_note(client, user_one_headers, "User One Note")

    client.delete(f"/notes/{note_one['id']}", headers=user_one_headers)

    user_two_headers = auth_headers("user2@example.com")
    note_two = create_note(client, user_two_headers, "User Two Note")

    client.delete(f"/notes/{note_two['id']}", headers=user_two_headers)

    response = client.delete("/notes/trash", headers=user_one_headers)

    assert response.status_code == 204

    user_one_trash = client.get("/notes/trash", headers=user_one_headers)
    user_two_trash = client.get("/notes/trash", headers=user_two_headers)

    assert user_one_trash.json() == []
    assert len(user_two_trash.json()) == 1
    assert user_two_trash.json()[0]["id"] == note_two["id"]


def test_deleting_already_trashed_note_returns_404(client, auth_headers):
    headers = auth_headers()
    note = create_note(client, headers)

    first_delete = client.delete(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert first_delete.status_code == 204

    second_delete = client.delete(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert second_delete.status_code == 404


def test_user_cannot_permanently_delete_another_users_note(
    client,
    auth_headers,
):
    user_one_headers = auth_headers("user1@example.com")
    note = create_note(client, user_one_headers)

    client.delete(
        f"/notes/{note['id']}",
        headers=user_one_headers,
    )

    user_two_headers = auth_headers("user2@example.com")

    response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=user_two_headers,
    )

    assert response.status_code == 404


def test_trash_is_sorted_by_newest_deletion_first(client, auth_headers):
    headers = auth_headers()

    first_note = create_note(client, headers, "First Note")
    second_note = create_note(client, headers, "Second Note")

    client.delete(f"/notes/{first_note['id']}", headers=headers)
    client.delete(f"/notes/{second_note['id']}", headers=headers)

    response = client.get("/notes/trash", headers=headers)

    assert response.status_code == 200

    trashed_notes = response.json()

    assert len(trashed_notes) == 2
    assert trashed_notes[0]["id"] == second_note["id"]
    assert trashed_notes[1]["id"] == first_note["id"]
