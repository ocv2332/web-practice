from fastapi import HTTPException, status

from infrastructure.database.connections.unit_of_work import UnitOfWork
from infrastructure.database.models.comments import Comment


async def get_editable_comment(
    uow: UnitOfWork, *, comment_id: int, user_id: int
) -> Comment:
    comment = await uow.comments.get_for_update(comment_id)
    if comment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Комментарий не найден",
        )

    if comment.user_id == user_id:
        return comment

    role = await uow.auth.get_role(user_id)
    if role not in {"moderator", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для изменения или удаления комментария",
        )

    return comment