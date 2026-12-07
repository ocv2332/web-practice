from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models.auth import User
from infrastructure.database.models.comments import Comment


class CommentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_page(
        self, movie_id: int, *, offset: int, limit: int
    ) -> list[tuple[Comment, str]]:
        statement = (
            select(Comment, User.name)
            .join(User, User.id == Comment.user_id)
            .where(Comment.movie_id == movie_id)
            .order_by(Comment.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return [(comment, name) for comment, name in (await self.session.execute(statement)).all()]

    async def create(self, *, movie_id: int, user_id: int, body: str) -> Comment:
        comment = Comment(movie_id=movie_id, user_id=user_id, body=body)
        self.session.add(comment)
        await self.session.flush()
        await self.session.refresh(comment)
        return comment

    async def get_for_update(self, comment_id: int) -> Comment | None:
        return await self.session.get(Comment, comment_id, with_for_update=True)

    async def delete(self, comment: Comment) -> None:
        await self.session.delete(comment)
