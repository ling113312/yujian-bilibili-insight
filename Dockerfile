FROM node:22-alpine AS h5
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PORT=7860
ENV HOST=0.0.0.0
ENV YUJIAN_NO_BROWSER=1
ENV YUJIAN_DATA_DIR=/data
RUN mkdir -p /data
VOLUME ["/data"]
COPY app.py requirements.txt ./
COPY --from=h5 /src/frontend/dist ./frontend/dist
EXPOSE 7860
CMD ["python", "app.py"]
