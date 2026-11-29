# Eftakher Rasul Portfolio v2

## Start locally (FastAPI backend required for uploads, reviews and CV management)
1. Extract the ZIP and open the folder in VS Code.
2. Run `python -m venv .venv`
3. Windows PowerShell: `.venv\\Scripts\\activate`
4. Run `pip install -r requirements.txt`
5. In PowerShell, configure a private admin password:
   ```powershell
   $env:ADMIN_PASSWORD="your-long-unique-password"
   ```
   Keep the same terminal open for the next step.
6. Start server: `uvicorn server:app --reload`
7. Visit `http://127.0.0.1:8000` and admin at `http://127.0.0.1:8000/admin.html`.
   Do not use VS Code Live Server (port `5500`) for admin actions; it serves files only and cannot handle the `/api/*` backend routes.

## Admin dashboard
Upload/replace your PDF CV, upload/delete project screenshots, approve reviews for public display, or delete reviews. Reviews are pending until approved. The CV is served from `/resume`.

The admin page must be served by the FastAPI app (`uvicorn server:app`), not a static preview server. If the public site is hosted separately as static files, deploy this FastAPI app as a backend and configure the host to route `/api/*`, `/resume`, and `/uploads/*` to it; otherwise admin requests will be rejected or return static-host errors such as `403 Forbidden`.

## Contact email
The contact form opens the visitor's default email app with a prefilled draft addressed to `aicourse005@gmail.com`. The visitor must press Send in that app. No SMTP credentials or email backend are needed for the form.

## Data
SQLite database: `portfolio.db`; uploads: `uploads/`. Back these up separately; they are intentionally excluded from Git because they may contain private data. The local resume PDF and unlicensed font file are also excluded. Set a strong `ADMIN_PASSWORD` and HTTPS in production. Do not expose the default password or commit private uploads/database to public GitHub. The starter uses shared-password authentication; use stronger authentication and rate limiting for production.

## Font
Your reference image names the typeface “Elgati Regular” but is only a specimen image, not a font file. The site loads `assets/Elgati-Regular.woff2` if you add a licensed font file. Until then it uses Bodoni Moda / Cormorant Garamond as close fallbacks.

## Before publishing
Replace profile photo placeholders and any LinkedIn/GitHub URLs that are not yours. The contact form uses the visitor's default email app. Submitted reviews stay private until approved in the admin dashboard, then appear on the homepage. Only publish genuine reviews with permission.

## Assistant
The floating assistant appears on every page and uses a local profile knowledge base. It is not yet a live LLM. Connect it to a secure backend to enable model-powered answers; never expose API keys in browser JavaScript.

## Add your profile photo
Place your original, full portrait image at `assets/profile.jpg`. The homepage and About page both use this same image. CSS uses `object-fit: contain` for profile photos, uploaded project screenshots, and admin previews so the complete image remains visible without cropping. Keep the original photo proportions; do not pre-crop it.
