# S5-01 — Image du moteur : l'API Flask du jeu, sans le dossier de travail.
# Construire depuis la racine du dépôt :
#   docker build -f docker/engine/Dockerfile -t gridworld-engine:s5 .
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.16 /uv /usr/local/bin/uv
WORKDIR /app
# Dépendances d'abord : cette couche reste en cache tant que le verrou ne change pas.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY gridworld/ gridworld/
COPY levels/ levels/
ENV PATH="/app/.venv/bin:$PATH"
# Écouter sur l'interface réseau du conteneur (sinon le port publié ne répond pas).
ENV GRIDWORLD_BIND=0.0.0.0
# Afficher tout de suite les messages du lanceur dans `docker logs`.
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m", "gridworld.api_render"]
CMD ["--level", "levels/n0.json"]
