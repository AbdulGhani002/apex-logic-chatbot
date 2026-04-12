# Apex Logic Chatbot Microservice

A self-contained Python chatbot with its own knowledge base — no external AI APIs required. Built with Flask, pattern matching, and TF-IDF retrieval.

## Features

- Knowledge base with Apex Logic services, pricing, process, and company info
- Lead capture flow: collects name, email, project needs, budget, and timeline
- Deal closing with automated follow-up recommendations
- Monthly newsletter sender (batched, SMTP-based)
- Chat analytics and lead tracking via MongoDB

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

The server starts on port 5001 by default.

## Environment Variables

| Variable         | Default                                    | Description                |
|------------------|--------------------------------------------|----------------------------|
| `MONGO_URI`      | `mongodb://127.0.0.1:27017/apex-logic`     | MongoDB connection string  |
| `CHATBOT_PORT`   | `5001`                                     | HTTP port                  |
| `ADMIN_PASSWORD`  | `admin`                                    | Bearer token for admin endpoints |
| `SMTP_HOST`      | *(empty)*                                  | SMTP server for newsletter |
| `SMTP_PORT`      | `587`                                      | SMTP port                  |
| `SMTP_USER`      | *(empty)*                                  | SMTP username              |
| `SMTP_PASS`      | *(empty)*                                  | SMTP password              |
| `SMTP_FROM`      | `newsletter@apex-logic.net`                | Newsletter sender address  |
| `SITE_URL`       | `https://www.apex-logic.net`               | Base URL for links         |

## API Endpoints

### `GET /health`
Health check. Returns `{ "status": "ok" }`.

### `POST /chat`
Send a message and get a reply.

```json
{
  "message": "What services do you offer?",
  "sessionId": "user-123"
}
```

Response:
```json
{
  "reply": "We build high-performance web applications..."
}
```

### `GET /leads`
View captured leads (requires `Authorization: Bearer <ADMIN_PASSWORD>` header).

### `GET /analytics`
Chatbot usage stats (requires `Authorization: Bearer <ADMIN_PASSWORD>` header).

## Newsletter

Send manually:
```bash
python newsletter.py
```

Or run the scheduler (checks daily, sends on last day of month):
```bash
python scheduler.py
```

Force immediate send:
```bash
SEND_NEWSLETTER_NOW=1 python scheduler.py
```

## Docker

```bash
docker build -t apex-chatbot .
docker run -p 5001:5001 -e MONGO_URI=mongodb://host.docker.internal:27017/apex-logic apex-chatbot
```
