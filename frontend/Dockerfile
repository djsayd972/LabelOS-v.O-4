COPY package.json ./
PAS :

COPY package.json yarn.lock ./
🛠️ Solution manuelle (si Save to Github ne fonctionne pas)
Sur GitHub, éditez directement frontend/Dockerfile et remplacez tout le contenu par :

# LabelOS Frontend - Railway Deployment
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package.json only (yarn.lock optional)
COPY package.json ./

# Install dependencies (without frozen lockfile)
RUN yarn install

# Copy source code
COPY . .

# Build argument for API URL
ARG REACT_APP_BACKEND_URL
ENV REACT_APP_BACKEND_URL=$REACT_APP_BACKEND_URL

# Build the app
RUN yarn build

# Production stage
FROM node:18-alpine AS runner
WORKDIR /app

# Install serve
RUN npm install -g serve

# Copy built files
COPY --from=builder /app/build ./build

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]
