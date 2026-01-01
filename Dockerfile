# Use an official Python runtime as a parent image
FROM python:3.10-slim
ENV PYTHONUNBUFFERED=1
# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Set the default command to run your profiler module
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]