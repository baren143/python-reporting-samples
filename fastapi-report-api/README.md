# Sales report API with FastAPI

![cover](cover.png)

A small REST API that serves sales figures from a CSV file as JSON. The data is made up.

## Endpoints

| Endpoint | Returns |
| --- | --- |
| `GET /health` | Status and number of rows loaded |
| `GET /summary?start=YYYY-MM-DD&end=YYYY-MM-DD` | Units and revenue for the range, with revenue by item |
| `GET /daily/{YYYY-MM-DD}` | One day's units, revenue and low-stock items |

Example responses are in `sample_responses.txt`.

## Run it

```bash
uvicorn app:app --reload           # then open http://127.0.0.1:8000/docs
pytest                             # 3 tests
```
