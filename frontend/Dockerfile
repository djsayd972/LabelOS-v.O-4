# LabelOS Frontend - Railway Deployment
# Build version: 2026-02-24-v3
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package.json ./

# Install dependencies
RUN yarn install --ignore-engines --network-timeout 100000

# Copy source code
COPY . .

# Build argument for API URL (with default fallback)
ARG REACT_APP_BACKEND_URL=https://fmsapp-io.up.railway.app
ENV REACT_APP_BACKEND_URL=$REACT_APP_BACKEND_URL

# Build the app
RUN yarn build

# Production stage - use nginx for better performance
FROM nginx:alpine AS runner

# Copy built files to nginx
COPY --from=builder /app/build /usr/share/nginx/html

# Copy nginx config for SPA routing
RUN echo 'server { \
    listen 80; \
    location / { \
        root /usr/share/nginx/html; \
        index index.html; \
        try_files $uri $uri/ /index.html; \
    } \
}' > /etc/nginx/conf.d/default.conf

# Railway uses PORT env variable - nginx needs custom config
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
