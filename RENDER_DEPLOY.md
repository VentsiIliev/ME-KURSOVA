# Render Deploy

This app is prepared for deployment on Render as a free Python web service.

## Files used by Render

- `web_app.py`
- `requirements.txt`
- `render.yaml`

## Before deploying

1. Push this project to a GitHub repository.
2. Make sure these files are committed:
   - `runner.py`
   - `web_app.py`
   - `requirements.txt`
   - `render.yaml`

## Deploy with Blueprint

1. Sign in to Render.
2. Click `New` -> `Blueprint`.
3. Connect the GitHub repository.
4. Render should detect `render.yaml`.
5. Confirm the new web service and deploy.

## Deploy manually

1. Sign in to Render.
2. Click `New` -> `Web Service`.
3. Connect the GitHub repository.
4. Use these settings:
   - Runtime: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python web_app.py`
   - Instance Type: `Free`

## Notes

- The app binds to `0.0.0.0` and reads the `PORT` environment variable, which Render requires.
- Generated PDFs are created in a temporary file and returned directly in the HTTP response, so no persistent disk setup is needed.
