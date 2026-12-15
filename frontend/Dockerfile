# syntax=docker/dockerfile:1.7
# Turaq web image: Vite build served as static files by unprivileged nginx (uid 101, port 8080).
# Assumes `npm ci && npm run build` writes the bundle to frontend/dist.

ARG NODE_IMAGE=node:22-alpine@sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498
ARG NGINX_IMAGE=nginxinc/nginx-unprivileged:1.29-alpine@sha256:0c79d56aee561a1d81c63f00eee5fb5fe29279560cdc55e91425133104c7fbe6

# ---------- build stage ----------
FROM ${NODE_IMAGE} AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# "1" makes the site say that its listings are invented.
ARG VITE_DEMO_DATA=""
# "0" takes the winter hat off the logo.
ARG VITE_HOLIDAY="1"
RUN VITE_DEMO_DATA="$VITE_DEMO_DATA" VITE_HOLIDAY="$VITE_HOLIDAY" npm run build

# ---------- runtime stage ----------
FROM ${NGINX_IMAGE} AS runtime
LABEL org.opencontainers.image.source="https://github.com/saym05/ai-native-production-engineering" \
      org.opencontainers.image.title="turaq-web"
USER root
RUN apk upgrade --no-cache
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/dist /usr/share/nginx/html
USER 101
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
