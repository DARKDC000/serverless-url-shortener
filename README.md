# Serverless URL Shortener (AWS)

A URL shortener with click counting, built with AWS SAM.

```
Client -> API Gateway (HTTP API) -> Lambda (Python) -> DynamoDB
```

| Method | Path | Purpose |
|---|---|---|
| POST | `/links` | Create a short link |
| GET | `/{code}` | Redirect and count the click |
| GET | `/links/{code}` | View click count |

## Run the tests
```bash
python -m unittest discover tests
```

## Deploy
Needs an AWS account, AWS CLI (configured), SAM CLI and Python 3.13.
```bash
sam build
sam deploy --guided
```
SAM may warn that the function has no authentication. This API is public by design.

## Try it
Replace `API_URL` with the `ApiUrl` output.
```bash
curl -X POST API_URL/links -d '{"url":"https://example.com"}'
curl -i API_URL/CODE
curl API_URL/links/CODE
```

## Clean up
```bash
sam delete
```

## Limitations
Anyone with the API URL can create links (requests are throttled). Add authentication before real use.
