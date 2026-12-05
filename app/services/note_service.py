
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models import Note, User
from app.schemas import NoteCreate, NoteUpdate


def get_owned_note(db: Session, user: User, note_id: int) -> Note:
    """Get an active note belonging to the current user."""
    note = db.get(Note, note_id)

    if (
        note is None
        or note.user_id != user.id
        or note.deleted_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    return note


def list_notes(db: Session, user: User) -> list[Note]:
    """List only active notes belonging to the current user."""
    stmt = (
        select(Note)
        .where(
            Note.user_id == user.id,
            Note.deleted_at.is_(None),
        )
        .order_by(Note.is_pinned.desc(), Note.updated_at.desc())
    )

    return list(db.scalars(stmt).all())


def create_note(db: Session, user: User, payload: NoteCreate) -> Note:
    """Create a new note."""
    note = Note(**payload.model_dump(), user_id=user.id)

    db.add(note)
    db.commit()
    db.refresh(note)

    return note


def update_note(
    db: Session,
    user: User,
    note_id: int,
    payload: NoteUpdate,
) -> Note:
    """Update an active note belonging to the current user."""
    note = get_owned_note(db, user, note_id)

    changes = payload.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in changes.items():
        setattr(note, field, value)

    db.commit()
    db.refresh(note)

    return note


def delete_note(db: Session, user: User, note_id: int) -> None:
    """Soft-delete a note by setting deleted_at."""
    note = db.get(Note, note_id)

    if (
        note is None
        or note.user_id != user.id
        or note.deleted_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    note.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()


def list_trash(db: Session, user: User) -> list[Note]:
    """List deleted notes, newest deletion first."""
    stmt = (
        select(Note)
        .where(
            Note.user_id == user.id,
            Note.deleted_at.is_not(None),
        )
        .order_by(Note.deleted_at.desc())
    )

    return list(db.scalars(stmt).all())


def restore_note(db: Session, user: User, note_id: int) -> Note:
    """Restore a deleted note."""
    note = db.get(Note, note_id)

    if note is None or note.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Note is already active",
        )

    note.deleted_at = None
    db.commit()
    db.refresh(note)

    return note


def empty_trash(db: Session, user: User) -> None:
    """Permanently delete all trashed notes belonging to the user."""
    stmt = select(Note).where(
        Note.user_id == user.id,
        Note.deleted_at.is_not(None),
    )

    notes = list(db.scalars(stmt).all())

    for note in notes:
        db.delete(note)

    db.commit()


def permanent_delete_note(
    db: Session,
    user: User,
    note_id: int,
) -> None:
    """Permanently delete a note only if it is already in trash."""
    note = db.get(Note, note_id)

    if note is None or note.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Active notes cannot be permanently deleted",
        )

    db.delete(note)
    db.commit()
