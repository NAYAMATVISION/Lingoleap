FROM node:20-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Next bakes the /api rewrite in at build time, so the backend address is a build argument.
ARG API_URL=http://localhost:8000
ENV API_URL=$API_URL
RUN npm run build
ENV PORT=3000
CMD ["npm", "run", "start"]
