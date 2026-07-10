FROM node:20-alpine

WORKDIR /app

# Install dependencies first (cached layer)
COPY package*.json ./
RUN npm install

# Source is mounted as a volume in dev — no COPY needed
EXPOSE 3000

# HOSTNAME env var makes Next.js bind to 0.0.0.0 in Docker
ENV HOSTNAME="0.0.0.0"
CMD ["npm", "run", "dev"]
