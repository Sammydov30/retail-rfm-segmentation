FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Download the dataset from UCI at run time, then run the segmentation.
CMD ["sh", "-c", "python -m src.get_data && python -m src.segment"]
