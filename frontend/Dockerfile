# ---------- Stage 1: install dependencies ----------
FROM node:24-alpine AS deps

WORKDIR /app

# Copy only the package files first, so this layer is cached
# until package.json or package-lock.json changes.
COPY package.json package-lock.json ./
RUN npm ci


# ---------- Stage 2: development ----------
# docker-compose.override.yml mounts the source folders over the copied
# code, so edits reload without a rebuild. node_modules stays in the image.
FROM deps AS dev

ENV NEXT_TELEMETRY_DISABLED=1

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0", "--port", "3000"]


# ---------- Stage 3: production build ----------
FROM deps AS builder

ENV NEXT_TELEMETRY_DISABLED=1

COPY . .
RUN npm run build


# ---------- Stage 4: production runtime ----------
# The default target. "output: standalone" in next.config.ts makes Next.js
# copy only the files the server needs, so the image has no dev tools.
FROM node:24-alpine AS runtime

WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000

RUN addgroup --system app && adduser --system --ingroup app app

COPY --from=builder --chown=app:app /app/.next/standalone ./
COPY --from=builder --chown=app:app /app/.next/static ./.next/static
COPY --from=builder --chown=app:app /app/public ./public

USER app

EXPOSE 3000

CMD ["node", "server.js"]
