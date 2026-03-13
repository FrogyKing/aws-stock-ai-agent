# AWS Stock AI Agent (AI Engineer Test)

This repository contains a comprehensive AI Agent solution deployed on AWS. It hosts a FastAPI endpoint using LangGraph and AWS Bedrock (AgentCore pattern) that queries real-time/historical stock prices and searching a local Knowledge Base.

## Architecture

This project meets all the technical requirements:
- **AWS Cognito** is used for user authentication and authorization.
- **FastAPI** handles the backend API routes and validates Cognito JWT tokens.
- **Langchain/LangGraph ReAct Agent** orchestrates tool execution using the `BedrockConverse` model (Amazon Nova Lite).
- **Tooling**: Includes `yfinance` tools (`retrieve_realtime_stock_price`, `retrieve_historical_stock_price`) and a local `knowledge_base` using **ChromaDB** running embedded in FastAPI to avoid the high recurring costs of AWS OpenSearch Serverless.
- **Observability**: Fully integrated with **Langfuse**.
- **Response Streaming**: Events are streamed from the LangGraph agent to the client using Server-Sent Events (SSE) via the `.astream()` runtime.
- **Infrastructure**: Terraform code provisions the Cognito User pool and sets up the foundation for continuous deployment.

## Local Setup & Deployment

### 1. Provision Infrastructure
Deploy AWS Cognito and retrieve your IDs:
```bash
cd infra
terraform init
terraform apply
```
After successful deployment, copy the `cognito_user_pool_id` and `cognito_client_id` outputs.

### 2. User Creation (Cognito)
Create a test user for the evaluation notebook:
```bash
aws cognito-idp admin-create-user --user-pool-id YOUR_POOL_ID --username evaluator@example.com --user-attributes Name=email,Value=evaluator@example.com Name=email_verified,Value=true --message-action SUPPRESS
aws cognito-idp admin-set-user-password --user-pool-id YOUR_POOL_ID --username evaluator@example.com --password "TempPassword123!" --permanent
```

### 3. Environment Setup
Fill in the `.env` file at the root of the project by copying `.env.example`:
```bash
cp .env.example .env
```
Ensure you provide AWS credentials with permissions for Amazon Bedrock (`bedrock:InvokeModel`).
Set up a free tier project in [Langfuse](https://cloud.langfuse.com/) and paste your `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`.

### 4. Run Backend Locally
Make sure you have Python 3.10+ installed.

```bash
# Install dependencies
pip install -r app/requirements.txt

# Run the FastAPI server
python -m app.main
```

### 5. Running the Evaluation Notebook
Open Jupyter Notebook and navigate to `notebook/demo.ipynb`. Follow the markdown cells to log in against the deployed AWS Cognito pool and query the FastAPI server.

## Future Cloud Deployment (AWS Lambda - Web Adapter)
The project includes a `Dockerfile` pre-configured with the **AWS Web Adapter** (`AWS_LWA_INVOKE_MODE=RESPONSE_STREAM`). 
This allows you to push the image to AWS ECR and deploy standard FastAPI `.astream()` endpoints serverless to AWS Lambda Function URLs with native response streaming support. All at a $0 AWS monthly cost!
