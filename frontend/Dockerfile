# Step 1: build the page. Step 2: keep only the finished files and a small web server.
FROM node:22-slim AS build
WORKDIR /page
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM caddy:2
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /page/dist /srv
