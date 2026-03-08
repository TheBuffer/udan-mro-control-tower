# Use AWS Lambda Python base image
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements
COPY requirements.txt .

# Install Python dependencies using pre-built wheels
# Use --only-binary to avoid building from source
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --only-binary :all: -r requirements.txt

# Copy application code
COPY src/ ${LAMBDA_TASK_ROOT}/src/

# Set the CMD to your handler
CMD ["src.lambdas.predictive_maintenance_inference.lambda_handler"]
