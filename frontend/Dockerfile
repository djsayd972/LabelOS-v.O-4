# LabelOS Frontend - Railway Deployment
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package.json only (yarn.lock optional)
COPY package.json ./

# Install dependencies (without frozen lockfile)
RUN yarn install --ignore-engines

# Copy source code
COPY . .

# Build argument for API URL
ARG REACT_APP_BACKEND_URL
ENV REACT_APP_BACKEND_URL=$REACT_APP_BACKEND_URL

# Build the app
RUN yarn build

# Production stage
FROM node:20-alpine AS runner
WORKDIR /app

# Install serve
RUN npm install -g serve

# Copy built files
COPY --from=builder /app/build ./build

# Railway uses PORT env variable
ENV PORT=3000
EXPOSE 3000

# Use shell form to allow variable expansion
CMD serve -s build -l $PORT
