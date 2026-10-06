# Phase 7 — Deployment

## Deployment architecture

The deployment uses one Docker web service containing the three existing application layers:

1. **Streamlit UI** — public-facing interface on Render's assigned `PORT`.
2. **FastAPI flight service** — internal service on `127.0.0.1:8000`.
3. **Rasa assistant** — internal service on `127.0.0.1:5005`.

The Streamlit application calls the FastAPI and Rasa services over localhost. This preserves the current application design while allowing the complete prototype to be deployed as one service.

## Local verification

From the project root:

```powershell
docker build -t ecotravel-advisor .
docker run --rm -p 8501:8501 ecotravel-advisor
```

Open:

```
http://localhost:8501
```

The container startup script waits for both internal services before exposing Streamlit.

## Render deployment

1. Push/merge the Phase 7 deployment changes to the branch you want to deploy.
2. In Render, create **New → Web Service** and connect the GitHub repository.
3. Select **Docker** as the runtime. Render can build directly from the repository's Dockerfile.
4. Set the health check path to:
   ```
   /_stcore/health
   ```
5. Deploy the service.
6. Open the generated `onrender.com` URL and test:
   - chatbot conversation;
   - trip-slot collection;
   - flight search;
   - low/medium/high sustainability ranking;
   - human-advisor handover.

## Resource note

Rasa + TensorFlow + Streamlit are substantially heavier than a simple Streamlit-only application. The free 512 MB Render web-service tier is unlikely to be sufficient for this combined process. Use a paid plan with at least 2 GB RAM if the free deployment is killed during startup or becomes unstable.

## Important project limitation

The current flight provider manager tries the configured Duffel test provider first and falls back to local flight data. A deployed demonstration should therefore be described as a prototype/test-data deployment unless production flight-provider credentials and production availability data are configured.

## Evidence for the report

Record these deployment artefacts:

- Git branch/commit containing the Docker deployment.
- Render service URL.
- Screenshot of the live Streamlit application.
- Screenshot of the Render deployment log showing a successful deployment.
- Screenshot showing a successful chatbot interaction.
- Screenshot showing ranked flight recommendations.
- Health-check result from the deployed service.

## Troubleshooting

### Rasa does not start

Check the Rasa log printed by `scripts/start_deployment.sh`. The most likely causes are insufficient memory or a dependency incompatibility.

### The UI loads but flight search fails

Check the FastAPI startup log. The Streamlit application expects the internal API at:

```
http://127.0.0.1:8000
```

### The UI loads but chatbot messages fail

Check the Rasa startup log. The Streamlit application expects Rasa at:

```
http://127.0.0.1:5005
```

### Render health check fails

Confirm that Streamlit is listening on `0.0.0.0` and using Render's `PORT` environment variable. The Docker command already does this.
