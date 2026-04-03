# Use the official Python image as the base image
FROM python:3.12-slim

# Set environment variables to prevent Python from writing pyc files and to buffer outputs
# ENV PYTHONDONTWRITEBYTECODE=1
# ENV PYTHONUNBUFFERED=1

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file to the container
# COPY requirements.txt /app/requirements.txt

# Install the required Python packages
# RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code to the container
# COPY . /app

# Expose the port that Flask runs on
# EXPOSE 5100

# Define the command to run your application
# CMD ["python", "app.py"]

# RUN pip install pipreqs
# RUN pipreqs /app

COPY ./requirements.txt /app
RUN pip install -r requirements.txt
COPY . .

EXPOSE 5100
ENV FLASK_APP=app.py
CMD [ "python", "app.py"]