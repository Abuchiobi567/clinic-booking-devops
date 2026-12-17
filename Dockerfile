# Docker image for the Community Clinic Appointment Booking component.
# Running a container executes the full test suite inside a fixed Python
# environment, so results are the same on any machine.

# Fixed Python version (slim = smaller image with fewer extra packages)
FROM python:3.11-slim

# Do not write .pyc files and show output straight away in logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Use UK time (GMT in winter, BST in summer) so "today" is the clinic's date.
# Without this the container uses UTC, which is one hour behind the UK in summer.
ENV TZ=Europe/London

WORKDIR /app

# Install dependencies first so Docker can reuse this layer when only code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the files needed to run and test the component
COPY pytest.ini VERSION ./
COPY src ./src
COPY scripts ./scripts
COPY tests ./tests

# Security: run as a normal user instead of root (least privilege)
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# Default action: run the automated tests
CMD ["python", "-m", "pytest", "-v"]
