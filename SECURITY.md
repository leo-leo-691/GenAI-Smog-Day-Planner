# Security Policy

## Overview

The **Smog-Day Planner** applies a defense-in-depth security model designed to safeguard user data, prevent denial-of-service and injection attacks, and isolate credentials at every layer of the architecture.

---

## Secrets Management

1. **No Hardcoded Secrets**: Secrets, credentials, or API keys are strictly prohibited in the codebase, `.env` files, Docker images, and git commit history.
2. **Google Secret Manager**: In production (Google Cloud Run), the Gemini API key is securely retrieved from Google Secret Manager (`my-api-key:latest`) and mounted directly as an environment variable (`GEMINI_API_KEY`) at container runtime.
3. **Least Privilege IAM**: The Cloud Run runtime service account (`1058287937317-compute@developer.gserviceaccount.com`) is granted only the narrow role `roles/secretmanager.secretAccessor` solely on the dedicated secret.
4. **Secret Obfuscation**: On the server, `GEMINI_API_KEY` is loaded through Pydantic's `SecretStr`. It is masked in memory representation, never logged, and never forwarded to client responses.
5. **Deterministic Offline Mode**: If no Gemini API key is present, the server gracefully runs in a deterministic fallback mode using verified algorithmic rules without failing or prompting for credentials.

---

## Security Controls List

| Threat Vector | Implemented Defense Mechanism |
| :--- | :--- |
| **Prompt Injection** | User-supplied profile data and notes are quarantined within distinct `<USER_PROFILE_DATA>` XML delimiter tags. User input is never merged into system prompts. Gemini outputs strictly adhere to a Pydantic JSON schema (`response_schema`), rejecting unapproved instruction overrides. |
| **Cross-Site Scripting (XSS)** | All user inputs are sanitized with strict character allow-lists (`sanitize_city`, `sanitize_note`). Output text is sanitized (`sanitize_llm_text`). Zero third-party JavaScript dependencies. Strict Content-Security-Policy (`default-src 'self'; script-src 'self'`). |
| **Request Flooding / DoS** | In-memory sliding-window rate limiter limits clients to 30 requests per minute per IP. On Google Cloud Run, `TRUSTED_PROXY_COUNT=1` extracts the genuine client IP from `X-Forwarded-For` without being vulnerable to client-side spoofing. |
| **Large Payload Attacks** | `MaxBodySizeMiddleware` streams and counts actual raw incoming bytes, aborting requests exceeding 16 KB with HTTP 413, even for chunked transfer-encoded payloads. |
| **Clickjacking & MIME-Sniffing** | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Cross-Origin-Opener-Policy: same-origin` headers are injected on all HTTP responses. |
| **CORS Abuse** | Strict origin validation (`CORSMiddleware`) configured with explicit allowed origins (`ALLOWED_ORIGINS`). Cross-origin requests with unauthorized origins are rejected. |
| **Stack Trace Leaks** | Global unhandled exception handler catches internal errors and returns a generic `{ "detail": "An unexpected internal error occurred." }` response (HTTP 500), preventing internal stack traces or database info from leaking. |
| **Container & Supply Chain** | Docker runs as an unprivileged non-root user (`appuser`, UID 10001). Pinned dependencies in `requirements.txt`. Continuous automated scanning with **Bandit** (SAST) and **pip-audit** (vulnerability scanning) in CI. |

---

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please follow responsible disclosure:

1. **Do not open a public GitHub issue.**
2. Send an email to the maintainers with a detailed description of the issue, reproduction steps, and potential impact.
3. Maintainers will acknowledge receipt within 24 hours and provide an estimated resolution timeline.
4. A security patch will be prepared on `main` and immediately deployed to production.
