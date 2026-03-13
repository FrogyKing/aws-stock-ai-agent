# Use the official AWS Lambda Python base image
FROM public.ecr.aws/lambda/python:3.11

# Add AWS Web Adapter to run standard FastAPI apps on Lambda
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:0.8.3 /opt/extensions/lambda-adapter /opt/extensions/lambda-adapter

# Set environment variables for the adapter and app
ENV PORT=8000
ENV AWS_LWA_INVOKE_MODE=RESPONSE_STREAM

COPY requirements.txt ${LAMBDA_TASK_ROOT}/requirements.txt
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Copy application code and data
COPY app/ ${LAMBDA_TASK_ROOT}/app
COPY data/ ${LAMBDA_TASK_ROOT}/data
COPY chroma_db/ ${LAMBDA_TASK_ROOT}/chroma_db

# Lambda needs to know the execution entrypoint, but Web Adapter overrides it:
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
