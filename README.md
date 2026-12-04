# João Sens | Senior Full Stack Software Engineer

## Overview
This repository acts as the central profile manifest and telemetry endpoint for GitHub profile presentation. It is architected to showcase core engineering capabilities, technical stack competencies, and live activity metrics using lightweight, markdown-compatible integrations.

## Core Tech Stack
- **Languages:** TypeScript, JavaScript, Python, Go
- **Frontend:** React, Next.js, Tailwind CSS, State Management (Redux/Zustand)
- **Backend:** Node.js, Express, NestJS, RESTful APIs, GraphQL, gRPC
- **Databases & Cache:** PostgreSQL, MongoDB, Redis
- **DevOps & Cloud:** Docker, Kubernetes, AWS, GitHub Actions, CI/CD Pipelines
- **Observability & Analytics:** GitHub Profile Counter, GitHub REST/GraphQL APIs

## Architecture & Features
- **Profile Telemetry:** Dynamic traffic monitoring integrated via badge endpoints (`komarev.com/ghpvc`).
- **Modular Presentation:** Structured markdown blocks optimized for GitHub render engine compatibility across light and dark modes.
- **Portfolio Manifest:** Centralized hub linking production repositories, open-source contributions, and technical write-ups.

## Local Customization & Deployment
1. **Clone Repository:**
   ```bash
   git clone https://github.com/joaosens/joaosens.git
   cd joaosens
   ```
2. **Configure Badges & Endpoints:**
   Update dynamic metrics query parameters in `README.md`:
   ```markdown
   ![PROFILE VIEWS](https://komarev.com/ghpvc/?username=YOUR_USERNAME&color=a855f7)
   ```
3. **Deploy:**
   Commit and push changes to the `main` branch to update the public profile layout immediately.