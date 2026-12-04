from .auth.admin import router as admin_router
from .auth.dependencies import require_user
from .auth.router import router as auth_router
from .main import create_app
from .middleware.roles import AdminRoleMiddleware
from .security.fernet import phone_cipher
from .whoami import router as whoami_router

app = create_app(
    current_user_dependency=require_user,
    phone_cipher=phone_cipher,
    partner_routers=(auth_router, admin_router, whoami_router),
)
app.add_middleware(AdminRoleMiddleware)
