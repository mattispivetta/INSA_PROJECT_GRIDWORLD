FROM node:22-alpine

WORKDIR /app

COPY . .

ENV FRONT_BIND=0.0.0.0

EXPOSE 8080

ENTRYPOINT ["node", "tools/serve.mjs"]
