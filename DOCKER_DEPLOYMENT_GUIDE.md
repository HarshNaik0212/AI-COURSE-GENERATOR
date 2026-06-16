# Docker + Ngrok Deployment Guide

Deploy CourseForge locally with Docker and expose it to the internet via ngrok.
When your PC is on, you can access the app from anywhere using the ngrok URL.

---

## Architecture

```
Internet → ngrok (https://xxxx.ngrok-free.app) → nginx:80 → frontend:3000 (/)
                                                   └→ backend:8000 (/api/, /ws/)
```

- **nginx** — reverse proxy on port 80
- **frontend** — Next.js (port 3000, internal only)
- **backend** — Django/Uvicorn (port 8000, internal only)
- **ngrok** — tunnels nginx:80 to a public HTTPS URL
- **PostgreSQL** — Neon (cloud, already configured)
- **Redis** — Upstash (cloud, already configured)

---

## Step-by-Step Setup

### 1. Install Docker Desktop

Download from https://www.docker.com/products/docker-desktop/

- Install and **restart** your PC
- After restart, open Docker Desktop and let it finish starting
- Verify in terminal:
  ```powershell
  docker --version
  docker compose version
  ```

### 2. Install ngrok & Get Auth Token

1. Download ngrok from https://ngrok.com/download
2. Extract `ngrok.exe` to a folder (e.g., `C:\ngrok\ngrok.exe`)
3. Add that folder to your system PATH (or note the full path)
4. Sign up at https://dashboard.ngrok.com/signup
5. Go to https://dashboard.ngrok.com/get-started/your-authtoken
6. Copy your authtoken

### 3. Set Your ngrok Authtoken

Create a `.env` file in the **project root** (same folder as `docker-compose.yml`):

```powershell
# In: c:\Users\rosha\Documents\Projects\AI COURSE GENERATOR\.env
NGROK_AUTHTOKEN=your_ngrok_authtoken_here
```

Replace `your_ngrok_authtoken_here` with the token from step 2.

### 4. Build & Start Everything

From the project root:

```powershell
cd "c:\Users\rosha\Documents\Projects\AI COURSE GENERATOR"

# Build all containers (first time or after code changes)
docker compose build

# Start all services
docker compose up -d
```

### 5. Get Your Public URL

After containers are running, ngrok assigns a public URL. Get it from:

- **Browser**: Open http://localhost:4040 (ngrok inspection UI) — your public URL is shown at the top
- **Terminal**:
  ```powershell
  docker compose logs ngrok
  ```
  Look for a line like: `tunnel=https://abc123.ngrok-free.app`

**That URL is your app!** Open it from any device — phone, another PC, etc.

### 6. Update Clerk Allowed Origins

Since ngrok gives you a public HTTPS URL, you need to tell Clerk about it:

1. Go to https://dashboard.clerk.com
2. Select your application
3. Go to **Paths** → add your ngrok URL (e.g., `https://abc123.ngrok-free.app`)
4. Go to **API Keys** → make sure the domain is allowed

### 7. Verify Everything Works

```powershell
# Check all containers are running
docker compose ps

# Check backend health
curl http://localhost/api/health/

# Check frontend
curl http://localhost/
```

---

## Common Commands

```powershell
# Start (detached)
docker compose up -d

# Stop
docker compose down

# Rebuild after code changes
docker compose build
docker compose up -d

# View logs
docker compose logs -f              # all services
docker compose logs -f backend      # backend only
docker compose logs -f frontend     # frontend only
docker compose logs -f ngrok        # ngrok URL

# Restart a single service
docker compose restart backend

# Clean start (removes volumes too)
docker compose down -v
docker compose up -d --build
```

---

## Important Notes

- **ngrok free tier**: URL changes every time you restart. Update Clerk origins each time.
- **ngrok paid tier**: You get a fixed subdomain — use `ngrok http --domain=your-domain nginx:80` instead.
- **PC must stay on**: If your PC sleeps/shuts down, the tunnel dies.
- **Database & Redis are cloud**: Neon PostgreSQL and Upstash Redis are already configured — no local DB needed.
- **Local dev still works**: Run `backend/start.bat` and `npm run dev` in frontend as before — the Docker setup is separate.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `docker compose build` fails on frontend | Delete `frontend/.next` and `frontend/node_modules`, then rebuild |
| Backend can't connect to DB | Check `backend/.env` has correct Neon DB credentials |
| ngrok shows "tunnel session failed" | Check `.env` has correct `NGROK_AUTHTOKEN` |
| CORS errors in browser | Add ngrok URL to `CORS_EXTRA_ORIGINS` in `backend/.env` and rebuild |
| WebSocket not connecting | Check ngrok URL uses `wss://` not `ws://` |
| 502 Bad Gateway | Run `docker compose restart backend frontend` |

---

## Files Created/Modified

| File | Purpose |
|------|---------|
| `backend/Dockerfile` | Backend container |
| `frontend/Dockerfile` | Frontend container (multi-stage build) |
| `docker/nginx/default.conf` | Nginx reverse proxy config |
| `docker/nginx/Dockerfile` | Nginx container |
| `docker-compose.yml` | Orchestrates all services |
| `backend/.dockerignore` | Excludes venv, cache from build |
| `frontend/.dockerignore` | Excludes node_modules from build |
| `.env` (project root) | ngrok authtoken |
| `frontend/next.config.js` | Added `output: 'standalone'` |
| `frontend/.env.local` | Updated for same-origin requests |
| Multiple frontend files | Removed hardcoded `localhost:8000` fallbacks |
