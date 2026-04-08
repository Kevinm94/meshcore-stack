FROM python:3.11-slim
RUN pip install pyserial --no-cache-dir
COPY bridge.py /bridge.py
CMD ["python3", "-u", "/bridge.py"]
