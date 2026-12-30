# Chat UI: build static files, serve them with nginx, and proxy /api to the API.
FROM node:22-alpine AS build
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Leave unset to call the API through this container's /api proxy.
ARG VITE_CTX_API_URL
ENV VITE_CTX_API_URL=${VITE_CTX_API_URL}
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/nginx.conf.template
COPY --from=build /web/dist /usr/share/nginx/html
# Where nginx forwards /api; the compose service name by default.
ENV CTX_API_UPSTREAM=http://api:8000
EXPOSE 80
ENTRYPOINT ["/bin/sh", "-c", "envsubst '${CTX_API_UPSTREAM}' < /etc/nginx/nginx.conf.template > /etc/nginx/nginx.conf && exec nginx -g 'daemon off;'"]
