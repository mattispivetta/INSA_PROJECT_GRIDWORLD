# S5-02 — Image du front : le serveur Node qui sert le renderer et relaie /api.
# Construire depuis la racine du dépôt :
#   docker build -t gridworld-front:s5 ./web-renderer
FROM node:22-alpine
WORKDIR /app
# Contexte = web-renderer/ : sprites, fixtures, modules JavaScript et serveur Node.
COPY . .
# Écouter sur l'interface réseau du conteneur pour que le port publié l'atteigne.
ENV FRONT_BIND=0.0.0.0
ENTRYPOINT ["node", "tools/serve.mjs"]
