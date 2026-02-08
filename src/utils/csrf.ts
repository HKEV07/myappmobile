// CSRF Token helper for API requests
export function getCsrfTokenFromCookie(): string | null {
    // For React Native, we can't access document.cookie
    // The CSRF token should be sent with credentials: 'include'
    // Django will handle it via the session cookie
    return null;
}

export function getCsrfHeaders(): HeadersInit {
    // For GET requests with @csrf_protect in Django,
    // we need to send the CSRF token from the cookie
    // Since React Native doesn't have direct cookie access,
    // we rely on credentials: 'include' to send session cookies
    // and Django's CSRF middleware should handle it
    return {};
}
