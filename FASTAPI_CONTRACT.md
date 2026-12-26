# Mindful Student — Python FastAPI Backend Contract

This frontend connects to a separate Python FastAPI backend configured via the public environment variable `VITE_API_BASE_URL` (e.g. `http://localhost:8000/api/v1`).

When `VITE_API_BASE_URL` is empty or the user selects **Demo Mode**, all requests are served by the deterministic synthetic data adapter in `src/services/api.ts` and persisted locally in `localStorage`.

## Recommended Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/auth/register` | Register a new student account (`name`, `email`, `password`, `university`) |
| `POST` | `/auth/login` | Authenticate student and return access token + profile |
| `POST` | `/auth/logout` | Invalidate current session |
| `POST` | `/auth/forgot-password` | Trigger password reset email or 2FA recovery |
| `GET` | `/students/me` | Fetch current student profile, preferences, and consent flags |
| `PATCH` | `/students/me` | Update student profile, avatar, pronouns, emergency contact |
| `DELETE` | `/students/me` | Permanently delete student account and wellness history |
| `PUT` | `/consent` | Save core and optional privacy consent choices |
| `POST` | `/onboarding` | Save onboarding baseline assessment and return initial wellness score |
| `GET` | `/dashboard` | Fetch aggregated wellness dashboard metrics, streak, and latest PHQ-4 |
| `GET` | `/assessments/phq4` | List weekly PHQ-4 submissions |
| `POST` | `/assessments/phq4` | Submit new PHQ-4 answers (`q1`..`q4` each `0..3`) |
| `GET` | `/activities` | List daily mindfulness, sleep, and mood logs |
| `POST` | `/activities` | Log a new daily activity or breathing session |
| `PATCH` | `/activities/{id}` | Mark activity complete or update duration |
| `DELETE` | `/activities/{id}` | Delete an activity entry |
| `POST` | `/mood` | Record current mood (`depressed` \| `sad` \| `neutral` \| `happy` \| `overjoyed`) |
| `GET` | `/score` | Fetch Wellness Score breakdown and historical trend |
| `GET` | `/analytics?range=week\|month\|quarter` | Return mood, stress, sleep, and PHQ-4 series |
| `GET` | `/journal` | List private journal entries (supports `q`, `emotion`) |
| `POST` | `/journal` | Create journal entry |
| `PATCH` | `/journal/{id}` | Edit journal entry |
| `DELETE` | `/journal/{id}` | Delete journal entry |
| `GET` | `/chat/conversations` | List AI companion conversations |
| `POST` | `/chat/conversations` | Create new conversation with style & goal settings |
| `DELETE` | `/chat/conversations/{id}` | Soft-delete conversation |
| `POST` | `/chat/conversations/{id}/messages` | Send student message and receive AI reply + detected emotion + crisis flag |
| `GET` | `/centres?q=&category=&open_now=` | Search campus and local mental-health centres |
| `GET` | `/settings/notifications` | Read notification preferences |
| `PATCH` | `/settings/notifications` | Update notification preferences |
| `GET` | `/students/me/export` | Export all student data as JSON |

## CORS Configuration (FastAPI)

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
