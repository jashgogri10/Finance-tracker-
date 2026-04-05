"""Authentication service handling login and user registration."""

from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserResponse


class AuthService:
    """Orchestrates user registration and JWT login workflows.

    This service sits between the route handlers and the CRUD layer,
    applying business rules that are above raw DB operations.
    """

    def __init__(self, db: AsyncSession) -> None:
        """Initialise the service with an injected database session.

        Args:
            db: The active async SQLAlchemy session for this request.
        """
        self._db = db

    async def register(self, payload: UserCreate) -> User:
        """Register a new user account.

        Ensures the email address is not already taken before creation.

        Args:
            payload: Validated registration data including plain-text password.

        Returns:
            The newly created User ORM instance.

        Raises:
            ConflictError: If the email is already registered.
        """
        existing = await crud.get_user_by_email(self._db, payload.email)
        if existing:
            raise ConflictError(f"Email '{payload.email}' is already registered.")
        return await crud.create_user(self._db, payload)

    async def login(self, email: str, password: str) -> TokenResponse:
        """Authenticate a user and return a signed JWT access token.

        Args:
            email: The user's email address.
            password: Plain-text password from the login request.

        Returns:
            A TokenResponse containing the JWT and embedded user data.

        Raises:
            UnauthorizedError: If the credentials are invalid or the account
                               is deactivated.
        """
        user = await crud.get_user_by_email(self._db, email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Incorrect email or password.")
        if not user.is_active:
            raise UnauthorizedError("This account has been deactivated.")

        token = create_access_token(
            data={"sub": str(user.id), "role": user.role.value}
        )
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )
