from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from .config import get_settings
from .database import database_reachable
from .ports import get_current_user
from .schemas import Envelope, HealthOut
from .websites import router


def create_app(*, current_user_dependency=None, phone_cipher=None, partner_routers=()):
    app = FastAPI(title='SitePulse Phase 1', version='1.0.0')
    app.state.phone_cipher = phone_cipher
    if current_user_dependency is not None:
        app.dependency_overrides[get_current_user] = current_user_dependency

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Do not echo input values (phone/passwords) or validator exception objects.
        details = '; '.join('.'.join(str(part) for part in e['loc']) + ': ' + e['msg'] for e in exc.errors())
        return JSONResponse(status_code=400, content={'success': False, 'data': None, 'error': details})

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse(status_code=exc.status_code, headers=exc.headers,
                            content={'success': False, 'data': None, 'error': str(exc.detail)})

    @app.exception_handler(IntegrityError)
    async def integrity_error(request, exc):
        return JSONResponse(status_code=400, content={'success': False, 'data': None, 'error': 'record conflicts with database constraints'})

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(Exception)
    async def server_error(request, exc):
        return JSONResponse(status_code=500, content={'success': False, 'data': None, 'error': 'server error'})

    @app.get('/api/v1/health', response_model=Envelope[HealthOut], tags=['health'])
    def health():
        settings = get_settings()
        return Envelope(data=HealthOut(hostname=settings.server_hostname, ip=settings.server_ip, database=database_reachable()))

    app.include_router(router)
    for partner_router in partner_routers:
        app.include_router(partner_router)

    # FastAPI generates 422 docs even when its handler returns 400. Match the
    # published contract to runtime behavior for all installed partner routes.
    original_openapi = app.openapi

    def openapi():
        schema = original_openapi()
        for path in schema['paths'].values():
            for operation in path.values():
                if isinstance(operation, dict) and 'responses' in operation:
                    responses = operation['responses']
                    responses.pop('422', None)
                    for code in ('400', '401', '403', '404', '500'):
                        responses.setdefault(code, {'description': 'Error', 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Envelope_NoneType_'}}}})
        return schema

    app.openapi = openapi
    return app


app = create_app()
