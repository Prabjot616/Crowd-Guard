# CrowdGuard — AI-Powered Crowd Safety Monitoring

Built for the Google APAC Hackathon. CrowdGuard analyzes crowd density from video feeds in near-real-time using Gemini (via Vertex AI), and provides risk assessments and recommended actions to help prevent stampede-type incidents in public spaces.

## Live Demo
- Frontend (Live Overlay Console): PASTE_YOUR_FRONTEND_URL_HERE
- Backend API: https://crowdguard-backend-195346897291.asia-south1.run.app/analyze

## Architecture
Video feed -> Cloud Run (Flask backend)
-> Vertex AI / Gemini 2.5 Flash (crowd density + risk analysis)
-> AlloyDB (event storage)
Frontend: Live Overlay Console (Cloud Run, static HTML/JS)
-> captures frames from video every 5s
-> calls backend /analyze endpoint
-> renders live risk overlay + reasoning
## GCP Services Used
- Vertex AI (Gemini 2.5 Flash) — crowd density estimation + risk reasoning
- Cloud Run — backend API + frontend hosting (2 services)
- AlloyDB — structured event storage
- Cloud Storage — sample crowd image dataset

## Folders
- `crowdguard-backend/` — Flask API, Gemini integration, AlloyDB writes
- `crowdguard-frontend/` — Live overlay console (HTML/JS/Canvas)

## Roadmap
- ADK-based autonomous agent for trend detection
- Pub/Sub event bus for multi-camera scaling
- BigQuery for historical analytics
- Fast local CV layer for sub-second detection, Gemini for reasoning

## Team
Dhatri
