from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware

from ..auth.dependencies import authenticated_user
from ..database import get_db
from ..models import User


def check_admin(user: User):
    if user.role != 'admin':
        raise HTTPException(403, 'admin access required')


def authorize_request(request: Request):
    session = get_db()
    try:
        check_admin(authenticated_user(request, next(session)))
    finally:
        session.close()


class AdminRoleMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Check the app-relative path, including redirects for trailing slashes.
        root = request.scope.get('root_path', '').rstrip('/')
        path = request.url.path
        if root and path.startswith(root + '/'):
            path = path[len(root):]
        if path.rstrip('/') == '/api/v1/admin' or path.startswith('/api/v1/admin/'):
            try:
                await run_in_threadpool(authorize_request, request)
            except HTTPException as error:
                return JSONResponse(
                    status_code=error.status_code,
                    content={'success': False, 'data': None, 'error': error.detail},
                )
        return await call_next(request)
