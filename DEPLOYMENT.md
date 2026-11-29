# Deployment

This project deploys as two services:

- Backend: FastAPI from `health_analyser`
- Frontend: Vite React from `frontend`

## Backend

Use the root `Dockerfile`. It installs Tesseract OCR on Linux and sets:

```env
TESSERACT_CMD=/usr/bin/tesseract
```

Set this environment variable on your hosting provider:

```env
GROQ_API_KEY=your_groq_api_key
```

Embeddings are generated locally with FastEmbed and stored in the `rag-docs-v3` Pinecone index.

For Render/Railway/Fly.io, deploy the repository root as a Docker service. The container starts:

```bash
uvicorn health_analyser.main:app --host 0.0.0.0 --port ${PORT}
```

Check the backend after deployment:

```text
https://your-backend-url/
```

It should return:

```json
{"message":"API is running"}
```

## Frontend

Deploy the `frontend` folder to Vercel or Netlify.

Set this environment variable in the frontend hosting dashboard:

```env
VITE_API_URL=https://your-backend-url
```

The frontend appends `/api`, `/analyse`, `/chat`, `/signup`, and `/login` to this base URL.

Build command:

```bash
npm run build
```

Output folder:

```text
dist
```

## Local Run

Backend:

```powershell
cd C:\Users\sdhanjal\Desktop\rag_app
.\.venv\Scripts\python.exe -m uvicorn health_analyser.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd C:\Users\sdhanjal\Desktop\rag_app\frontend
$env:Path = "C:\Users\sdhanjal\Desktop\rag_app\tools\node;$env:Path"
npm.cmd run dev -- --host 127.0.0.1
```
