FROM node:22.23.1-bookworm-slim AS builder
WORKDIR /app
COPY proj/vue-notus-main/package*.json ./
RUN npm ci --legacy-peer-deps --no-audit --no-fund
COPY proj/vue-notus-main/babel.config.js proj/vue-notus-main/vue.config.js ./
COPY proj/vue-notus-main/public ./public
COPY proj/vue-notus-main/src ./src
RUN ./node_modules/.bin/vue-cli-service build
FROM nginx:1.28.0-alpine
COPY revision/deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
