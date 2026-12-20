# Deploying on AWS

The app was built and tested locally (Docker + free providers) because AWS access only comes in the finals. Every
AWS service sits behind the same interface as its local stand-in, so moving to AWS is configuration, not code.

| Part | Local (built and measured) | AWS (this template) | Switch |
|---|---|---|---|
| Answer model | gpt-oss-120b / 20b on Groq | **the same gpt-oss models on Bedrock** (or Claude on Bedrock) | `LLM_PROVIDER=bedrock` |
| Embeddings | Gemini 768-dim | Cohere Embed Multilingual v3 on Bedrock, 1024-dim (Hindi + English) | `EMBED_PROVIDER=bedrock`, `EMBED_DIM=1024` |
| OCR (scanned PDFs) | Tesseract | Textract | `OCR_PROVIDER=textract` |
| Database + vectors | PostgreSQL 16 + pgvector (Docker) | RDS PostgreSQL 16 + pgvector | `POSTGRES_HOST` (set by the template) |
| API + widget + admin | uvicorn | ECS Fargate behind an ALB, CPU auto-scaling | same image |
| Daily refresh | in-process scheduler / admin console | EventBridge Scheduler → ECS task `python -m ingest.refresh full` | `REFRESH_DAILY_AT=` (off in API tasks) |
| Secrets | `.env` | Secrets Manager (DB password managed by RDS, admin key generated) | injected by ECS |
| Model credentials | API keys | **ECS task role** (IAM) - no keys anywhere | - |
| Speech-to-text | Groq Whisper | browser recognition (`STT_PROVIDER=browser`); Amazon Transcribe adapter is the next step | - |

Code: `core/providers/bedrock.py` (BedrockLLM via the Converse API, BedrockEmbedder, TextractOCR),
`config/prod.env` (non-secret defaults), `infra/aws/template.yaml` (CloudFormation), `Dockerfile`,
`ingest/refresh.py` (scheduled refresh). Tested with fake AWS clients (`tests/test_aws.py`); **not yet run against a
real AWS account**.

## Configuration per environment

`APP_ENV` = `dev` | `test` | `prod` picks `config/<env>.env`. Order (first wins): real environment variables (ECS
task) > `.env` (local secrets) > `config/<env>.env` > defaults in code. Profiles never hold secrets.

- **dev** - your PC: Groq + Gemini + Tesseract, Docker database on port 5433.
- **test** - CI and load tests: stub model and embeddings (no external calls; refused when `APP_ENV=prod`).
- **prod** - AWS: Bedrock + Textract, RDS with TLS (`sslmode=require`), 2 processes × 40 threads per task.

## Deploy

Needs: a VPC with 2 public and 2 private subnets (NAT gateway: tasks call Bedrock and crawl au.bank.in), Bedrock model
access enabled for the three model ids in the region, an ECR repository.

```bash
# 1. image
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <acct>.dkr.ecr.ap-south-1.amazonaws.com
docker build -t <acct>.dkr.ecr.ap-south-1.amazonaws.com/au-assistant:2026-12-20 .
docker push <acct>.dkr.ecr.ap-south-1.amazonaws.com/au-assistant:2026-12-20

# 2. stack
aws cloudformation deploy --stack-name au-assistant-prod --template-file infra/aws/template.yaml \
  --capabilities CAPABILITY_IAM --parameter-overrides \
  VpcId=vpc-... PublicSubnetIds=subnet-a,subnet-b PrivateSubnetIds=subnet-c,subnet-d \
  ImageUri=<acct>.dkr.ecr.ap-south-1.amazonaws.com/au-assistant:2026-12-20 \
  AllowedOrigins=https://www.au.bank.in CertificateArn=arn:aws:acm:...

# 3. first index (the database starts empty): run the refresh task once, then watch its log
aws ecs run-task --cluster <ClusterName> --task-definition <RefreshTaskDefinition> --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-c],securityGroups=[sg-...]}"
```

The schema (tables, `CREATE EXTENSION vector`) is applied by the app at start-up. The first full build embeds about
19,000 chunks (Cohere: well under $5). After that the scheduled task runs nightly at 03:00 IST; a failed or partial
run never replaces the active index.

Admin console: `<ApiUrl>/admin`, key from the `AdminKeySecretArn` secret.

## Capacity (from the load test)

One API process served **100 concurrent users within target (p95 2.8 s, 0 errors)** and peaks at ~24 answers/s;
above that it is CPU-bound (more threads made it slower). Each task runs 2 processes, and the service scales out on
CPU (target 60 %, 2-10 tasks). The model's own throughput is set by the Bedrock quota for the account.

## Before production

- **Crawler allow-listing**: AU's firewall blocks automated requests to HTML pages (docs/LIMITATIONS.md §1). The
  crawler identifies itself honestly; the bank's web team must allow its user agent / the NAT IP.
- Shared cache and rate limits across tasks: add ElastiCache Redis and set `REDIS_URL` (without it each process keeps
  its own, which is safe but less efficient).
- Database connection pool (RDS Proxy or psycopg_pool) before going beyond ~10 tasks.
- WAF on the load balancer; CloudWatch alarms on 5xx, p95 latency and the refresh task's exit code.