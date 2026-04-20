"""서비스 계층 공통 예외."""


class ServiceError(RuntimeError):
    """서비스 계층 기본 예외."""


class ResourceConflictError(ServiceError):
    """중복 또는 충돌 상황."""


class ResourceNotFoundError(ServiceError):
    """리소스를 찾을 수 없는 상황."""
