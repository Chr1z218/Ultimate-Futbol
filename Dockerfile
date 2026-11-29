FROM python:3.12-slim
WORKDIR /app
COPY FIFA_27.html room_server.py ./
RUN useradd --system --uid 10001 football
USER football
ENV PORT=10000 PUBLIC_HOST=1 PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["python", "room_server.py"]
