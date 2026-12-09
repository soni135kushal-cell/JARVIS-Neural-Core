# JARVIS — GitHub Pages frontend + hosted Python backend

This package keeps the original JARVIS interface (3D core, HUD, themes, voice recognition/speech, hand tracking, and voice commands) and separates its browser UI from the Python/Groq API for GitHub Pages deployment.

## Important
- GitHub Pages only hosts the static frontend. The Python backend must be deployed separately (for example, on Render).
- The Groq key is not included. Add it as a private backend environment variable named `GROQ_API_KEY`.
- The hosted backend cannot execute Android `am start` commands on your phone. It returns Android intent URLs/web fallbacks to the browser; app-launch behavior depends on Chrome/Android compatibility.
- Camera and microphone require browser permissions and HTTPS.
- The original uploaded Python file contained an exposed Groq API key. Revoke it and use a new key privately. Never commit it.

## GitHub Pages frontend
1. Upload the contents of `frontend/` to the root of your GitHub repository (`index.html`, `config.js`, `manifest.json`).
2. Edit `config.js`: replace `https://YOUR-BACKEND-URL` with the backend public URL.
3. Repository Settings → Pages → deploy from branch → `main` and `/ (root)` → Save.
4. Open your GitHub Pages URL.

## Render backend
1. Deploy this repository as a Render Web Service with Root Directory `backend`.
2. Build command: `pip install -r requirements.txt`
3. Start command: `gunicorn app:app`
4. Add environment variable `GROQ_API_KEY` using your newly rotated key (private).
5. Copy the service URL into `frontend/config.js` and redeploy GitHub Pages.

## Test backend
Open `<backend-url>/api/status`. It should return JSON with `ok: true` when the private Groq key is configured.
