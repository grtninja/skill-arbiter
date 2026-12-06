---
name: "trello"
metadata:
  author: "grtninja"
  canonical_source: "https://github.com/grtninja/skill-arbiter"
description: "Manage Trello boards, lists, and cards via the Trello REST API."
---

# Trello Skill

Manage Trello boards, lists, and cards directly from OpenClaw.

## Setup

1. Get your Trello API key from the Trello app-key page.
2. Generate a token from the same Trello developer surface.
3. Set environment variables:
   ```bash
   export TRELLO_API_KEY="your-api-key"
   export TRELLO_TOKEN="your-token"
   ```

## Usage

Use a single authenticated Trello REST API request template and keep the token out of logs:

```bash
curl -s --request GET "$TRELLO_API_URL/1/members/me/boards" \
  --get \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN"
```

For fuller request examples, payload shapes, and endpoint patterns, load:

- `references/api-workflows.md`

### List boards

- Request `GET /1/members/me/boards`
- Filter the response to `{name, id}`

### List lists in a board

- Request `GET /1/boards/{boardId}/lists`
- Filter the response to `{name, id}`

### List cards in a list

- Request `GET /1/lists/{listId}/cards`
- Filter the response to `{name, id, desc}`

### Create a card

- Request `POST /1/cards`
- Required fields: `idList`, `name`
- Optional field: `desc`

### Move a card to another list

- Request `PUT /1/cards/{cardId}`
- Set `idList={newListId}`

### Add a comment to a card

- Request `POST /1/cards/{cardId}/actions/comments`
- Set `text=Your comment here`

### Archive a card

- Request `PUT /1/cards/{cardId}`
- Set `closed=true`

## Notes

- Board/List/Card IDs can be found in the Trello URL or via the list commands
- The API key and token provide full access to your Trello account - keep them secret!
- Rate limits: 300 requests per 10 seconds per API key; 100 requests per 10 seconds per token; `/1/members` endpoints are limited to 100 requests per 900 seconds

## Guardrails

- Use local or trusted tools only; avoid untrusted install pipelines.
- Do not paste secrets/tokens into chat output.
- Confirm the target board/list/card before any write, move, or archive action.
- Keep outputs in deterministic local paths for reproducible review.
