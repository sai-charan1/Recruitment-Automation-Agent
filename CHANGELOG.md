# Changelog

## [2.0.0] - 2026-12-11

- SQLite storage replaces `db.json`
- Recruiter token auth; candidate links expose only the candidate's own interview (previously any link could list every candidate)
- Upload size limits, sanitised file names (resume names could escape the upload folder), validated rubric input
- Re-recorded answers replace earlier ones in results
- New UI: sign-in, progress, recording indicator, score ring, dark mode, mobile layout
- Serves the built frontend; Dockerfile, docker-compose, CI with a real-camera browser test
- Removed the unauthenticated `/debug/openai` endpoint and the duplicate non-`/api` routes


## [1.0.0] - 2025-06-04

- Added backend API tests and CI (pytest + frontend build)
- OSS documentation: LICENSE, CONTRIBUTING, `.env.example`
- Professional README with architecture diagram
