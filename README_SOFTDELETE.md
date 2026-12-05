# Soft Delete Implementation – NoteVault

## 1. Overview

This assignment implements soft deletion for notes in the NoteVault application.

Instead of immediately removing a note from the database, the application marks it as deleted using a `deleted_at` timestamp. Deleted notes can be viewed in the trash, restored, or permanently deleted.

## 2. Database Changes

Added a nullable `deleted_at` column to the `notes` table.

- `NULL`: The note is active.
- Timestamp value: The note has been moved to the trash.

The column is indexed to support efficient filtering.

### Migration

Created an Alembic migration to add the column and its index.

Upgrade:
- Adds the nullable `deleted_at` column.
- Creates an index on `deleted_at`.

Downgrade:
- Removes the index.
- Removes the `deleted_at` column.

To apply migrations:

```bash
alembic upgrade head
```

To roll back the latest migration:

```bash
alembic downgrade -1
```

## 3. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| DELETE | `/notes/{id}` | Move a note to trash |
| GET | `/notes` | List active notes |
| GET | `/notes/{id}` | Retrieve an active note |
| PATCH | `/notes/{id}` | Update an active note |
| GET | `/notes/trash` | List deleted notes |
| DELETE | `/notes/trash` | Permanently delete all trashed notes belonging to the current user |
| POST | `/notes/{id}/restore` | Restore a deleted note |
| DELETE | `/notes/{id}/permanent` | Permanently delete a trashed note |

## 4. Business Logic

Soft-delete operations are implemented in `app/services/note_service.py`.

The service layer handles:

- Setting `deleted_at` when deleting a note.
- Filtering active notes from normal note queries.
- Retrieving trashed notes in descending deletion-time order.
- Restoring notes by setting `deleted_at` back to `NULL`.
- Permanently deleting individual trashed notes.
- Permanently deleting all trashed notes belonging to the current user.

## 5. HTTP Status Codes

| Status code | Meaning |
|---|---|
| 200 | Successful retrieval or restoration |
| 204 | Successful deletion |
| 404 | Note not found, not owned by the current user, or already trashed when requesting normal deletion |
| 409 | Attempt to restore an active note or permanently delete an active note |

Ownership checks ensure users can only manage their own notes.

## 6. Relationship Considerations

The application contains SQLAlchemy relationships between:

- `User` and `Note`
- `Note` and `Tag`

Soft deletion does not remove a note from these relationships because the note remains in the database.

The normal note endpoints explicitly filter out deleted notes. The `/users/me` endpoint returns `UserRead`, which does not expose the user's notes.

Any future endpoint that serializes `User.notes` or `Tag.notes` directly should explicitly filter out notes where `deleted_at` is not `NULL`.

## 7. Automated Testing

Automated tests are implemented using:

- pytest
- FastAPI TestClient
- SQLAlchemy
- An isolated in-memory SQLite database

The tests cover:

1. Moving a note to trash.
2. Excluding deleted notes from active-note listings.
3. Preventing normal retrieval of deleted notes.
4. Restoring deleted notes.
5. Rejecting restoration of active notes.
6. Rejecting permanent deletion of active notes.
7. Permanently deleting trashed notes.
8. Preventing access to another user's notes.
9. Preventing restoration of another user's notes.
10. Emptying only the current user's trash.
11. Rejecting repeated soft deletion.
12. Preventing permanent deletion of another user's note.
13. Sorting trashed notes by newest deletion first.

### Run the tests

```bash
python -m pytest tests -v
```

### Test result

**13 tests passed.**

## 8. Files Changed or Added

- `app/models/note.py`
- `app/services/note_service.py`
- `app/schemas/note.py`
- `app/schemas/__init__.py`
- `app/routers/notes.py`
- `alembic/versions/` – migration adding `deleted_at`
- `tests/conftest.py`
- `tests/test_soft_delete.py`
- `README_SOFTDELETE.md`

## 9. Conclusion

Soft deletion has been implemented and verified through 13 automated tests.

The implementation supports moving notes to trash, viewing deleted notes, restoring notes, and permanently deleting notes while maintaining user ownership restrictions.