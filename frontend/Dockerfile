# LabelOS Frontend - Railway Deployment
# Build version: 2026-02-24-v4
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package.json ./

# Install dependencies
RUN yarn install --ignore-engines --network-timeout 100000

# Copy source code  
COPY . .

# Build argument for API URL
ARG REACT_APP_BACKEND_URL
ENV REACT_APP_BACKEND_URL=${REACT_APP_BACKEND_URL:-https://fmsapp-io.up.railway.app}

# Build the app
RUN yarn build && ls -la build/

# Production stage
FROM node:20-alpine
WORKDIR /app

# Install serve globally
RUN npm install -g serve@14

# Copy built files
COPY --from=builder /app/build ./build

# Verify build exists
RUN ls -la build/

# Default port (Railway will override with $PORT)
ENV PORT=3000

EXPOSE 3000

# Start serve - listen on 0.0.0.0 to accept external connections
CMD ["sh", "-c", "echo Starting on port $PORT && serve -s build -l tcp://0.0.0.0:$PORT"]
