"""Domain exceptions translated into HTTP responses by the application error handlers."""

from __future__ import annotations


class TerraScopeError(Exception):
    """Base class for errors whose message is safe to show to the end user.

    Attributes:
        status_code: HTTP status returned to the client.
        code: Stable machine-readable error identifier.
        message: User-facing message (Turkish).
    """

    status_code: int = 500
    code: str = "INTERNAL_ERROR"
    default_message: str = "Beklenmeyen bir hata oluştu."

    def __init__(self, message: str | None = None, *, code: str | None = None) -> None:
        self.message = message or self.default_message
        if code is not None:
            self.code = code
        super().__init__(self.message)

    def to_dict(self) -> dict[str, str]:
        return {"error": self.message, "code": self.code}


class InvalidRequestError(TerraScopeError):
    status_code = 400
    code = "INVALID_REQUEST"
    default_message = "İstek parametreleri geçersiz."


class NoDataError(TerraScopeError):
    status_code = 422
    code = "NO_DATA"
    default_message = "Seçilen alan ve tarih aralığı için geçerli uydu verisi bulunamadı."


class CredentialsRequiredError(TerraScopeError):
    status_code = 401
    code = "CREDENTIALS_REQUIRED"
    default_message = (
        "Analiz için kendi uydu verisi anahtarınızı girin veya hazır örneği görüntüleyin."
    )


class CredentialsRejectedError(TerraScopeError):
    status_code = 401
    code = "CREDENTIALS_REJECTED"
    default_message = "Anahtar kabul edilmedi. İstemci kimliğini ve parolayı kontrol edin."


class AccountRefusedError(TerraScopeError):
    status_code = 403
    code = "ACCOUNT_REFUSED"
    default_message = (
        "Uydu veri hesabı isteği reddetti. Hesabın süresi veya kotası dolmuş olabilir."
    )


class RateLimitError(TerraScopeError):
    status_code = 429
    code = "RATE_LIMITED"
    default_message = "Kısa sürede çok fazla analiz istediniz. Biraz bekleyip tekrar deneyin."


class QuotaExceededError(TerraScopeError):
    status_code = 429
    code = "QUOTA_EXCEEDED"
    default_message = "Bugünkü uydu verisi kotası doldu. Lütfen yarın tekrar deneyin."


class UpstreamServiceError(TerraScopeError):
    status_code = 502
    code = "UPSTREAM_ERROR"
    default_message = "Uydu veri servisine şu anda ulaşılamıyor. Lütfen daha sonra tekrar deneyin."


class ServerBusyError(TerraScopeError):
    status_code = 503
    code = "SERVER_BUSY"
    default_message = "Şu anda başka analizler çalışıyor. Biraz bekleyip tekrar deneyin."


class ConfigurationError(TerraScopeError):
    status_code = 500
    code = "CONFIGURATION_ERROR"
    default_message = "Sunucu yapılandırması eksik."
