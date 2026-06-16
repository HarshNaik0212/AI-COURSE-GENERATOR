# Leapcell Deployment Checklist

## Pre-Deployment

### 1. Environment Variables Required in Leapcell

**Django Settings:**
```
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_SECRET_KEY=<your-strong-secret-key>
ALLOWED_HOSTS=<your-leapcell-domain>,<your-custom-domain>
DEBUG=False
```

**Database (Neon PostgreSQL):**
```
DATABASE_URL=postgresql://<user>:<password>@<host>/<dbname>?sslmode=require
DB_NAME=CourseForge
DB_USER=<db-user>
DB_PASSWORD=<db-password>
DB_HOST=<db-host>
DB_PORT=5432
```

**Redis (Upstash):**
```
REDIS_URL=rediss://default:<password>@<host>:6379
REDIS_HOST=<redis-host>
REDIS_PORT=6379
```

**Clerk Authentication:**
```
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
CLERK_SECRET_KEY=sk_test_...
CLERK_JWKS_URL=https://<your-clerk-instance>.clerk.accounts.dev/.well-known/jwks.json
CLERK_WEBHOOK_SECRET=whsec_...
```

**OpenRouter (LLM):**
```
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_LLM_MODEL=qwen/qwen-2.5-7b-instruct
OPENROUTER_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
OPENROUTER_RERANKER_MODEL=cohere/rerank-v3.5
EMBEDDING_DIM=1536
```

**Vector Database (Zilliz/Milvus):**
```
ZILLIZ_URI=https://<your-instance>.serverless.gcp-us-west1.cloud.zilliz.com
ZILLIZ_TOKEN=<zilliz-token>
ZILLIZ_COLLECTION=course_chunks
ZILLIZ_USER=db_<user-id>
ZILLIZ_PASSWORD=<password>
```

**External APIs:**
```
TAVILY_API_KEY=tvly-dev-...
JUDGE0_API_URL=https://judge0-ce.p.rapidapi.com
JUDGE0_API_KEY=<judge0-api-key>
JUDGE0_API_HOST=judge0-ce.p.rapidapi.com
```

**CORS (CRITICAL):**
```
CORS_EXTRA_ORIGINS=https://course-forge-delta.vercel.app,https://your-production-frontend.com
```

**Optional:**
```
SECURE_SSL_REDIRECT=True  # Already default in production settings
LOG_DIR=/var/log/learnai  # For file-based logging
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_HOST_USER=<email-user>
EMAIL_HOST_PASSWORD=<email-password>
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

### 2. Build Configuration

**Start Command:**
```
daphne -b 0.0.0.0 -p $PORT config.asgi:application
```

**Build Steps:**
```bash
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
```

### 3. Port Configuration

- Leapcell typically assigns `$PORT` environment variable
- Make sure your start command uses `-p $PORT` or `-p 8000`

### 4. Database Migrations

**Run migrations after deployment:**
```bash
python manage.py migrate
python manage.py collectstatic --noinput
```

Or add to your deployment script:
```bash
python manage.py migrate --noinput
python manage.py collectstatic --noinput
```

## Post-Deployment Verification

### 1. Health Checks

- Visit `https://<your-domain>/health` - should return 200 OK
- Visit `https://<your-domain>/api/health/` - should return API health

### 2. WebSocket Test

- Connect to `wss://<your-domain>/ws/chat/?token=<jwt>`
- Should authenticate and receive welcome message
- Check logs for "WS connected" message

### 3. API Endpoints

- `GET /api/courses/` - should return user's courses
- `GET /api/users/me/` - should return authenticated user
- `GET /api/conversations/` - should return chat sessions

### 4. Check Logs

- Look for any ERROR or CRITICAL logs
- Verify no import errors (especially generator.py syntax)
- Confirm WebSocket connections are stable
- Check that title polling is not spamming (max 10 attempts)

## Common Issues & Solutions

### Issue: f-string SyntaxError on deployment
**Solution:** Already fixed in this commit. The `\n` in f-string expressions was causing Python 3.12+ syntax errors.

### Issue: WebSocket disconnects immediately (code 1006)
**Solution:** Already fixed. Initialization now uses fast path (<1s instead of 8-9s).

### Issue: 301 redirects on API calls
**Solution:** Already fixed. `APPEND_SLASH=False` prevents trailing slash redirects.

### Issue: CORS errors
**Solution:** Add your frontend domain to `CORS_EXTRA_ORIGINS` env variable.

### Issue: Course generation fails
**Solution:** Verify OpenRouter API key and Zilliz credentials are correct.

### Issue: WebSocket authentication fails
**Solution:** Verify Clerk keys and JWKS URL are correct.

## Leapcell-Specific Notes

1. **File System**: Leapcell may have ephemeral filesystem. Don't rely on local file storage.
2. **Logs**: Check Leapcell dashboard for real-time logs.
3. **Scaling**: If using multiple instances, ensure Redis is configured for channel layer.
4. **SSL**: Leapcell typically handles SSL termination. Set `SECURE_SSL_REDIRECT=True`.

## Frontend (Vercel) Environment Variables

If deploying frontend to Vercel:
```
NEXT_PUBLIC_API_URL=https://<your-leapcell-backend-domain>
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
```

The WebSocket URL is automatically derived from `NEXT_PUBLIC_API_URL` (http→ws, https→wss).

## Rollback Procedure

If deployment fails:
1. Go to Leapcell dashboard → Deployments
2. Click previous successful deployment → Redeploy
3. Or rollback git commit and redeploy

## Security Checklist

- [x] `DEBUG=False` in production
- [x] Strong `DJANGO_SECRET_KEY` set
- [x] `ALLOWED_HOSTS` restricted to your domains
- [x] `SECURE_SSL_REDIRECT=True` for HTTPS
- [x] `CORS_EXTRA_ORIGINS` only includes your frontend domains
- [x] Database credentials use strong passwords
- [x] API keys (OpenRouter, Clerk, etc.) are not committed to git
- [x] `.env` file is in `.gitignore`
