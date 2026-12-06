# Trello API Workflows

Use these detailed request templates only after the user confirms the target board, list, or card.

## Base Variables

```bash
export TRELLO_API_URL="${TRELLO_API_URL:-https://api.trello.com}"
export TRELLO_API_KEY="your-api-key"
export TRELLO_TOKEN="your-token"
```

## List Boards

```bash
curl -s "$TRELLO_API_URL/1/members/me/boards" \
  --get \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" \
  --data-urlencode "fields=name,id" | jq
```

## List Lists In A Board

```bash
curl -s "$TRELLO_API_URL/1/boards/{boardId}/lists" \
  --get \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" | jq '.[] | {name, id}'
```

## List Cards In A List

```bash
curl -s "$TRELLO_API_URL/1/lists/{listId}/cards" \
  --get \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" | jq '.[] | {name, id, desc}'
```

## Create A Card

```bash
curl -s --request POST "$TRELLO_API_URL/1/cards" \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" \
  --data-urlencode "idList={listId}" \
  --data-urlencode "name=Card Title" \
  --data-urlencode "desc=Card description"
```

## Move A Card

```bash
curl -s --request PUT "$TRELLO_API_URL/1/cards/{cardId}" \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" \
  --data-urlencode "idList={newListId}"
```

## Comment On A Card

```bash
curl -s --request POST "$TRELLO_API_URL/1/cards/{cardId}/actions/comments" \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" \
  --data-urlencode "text=Your comment here"
```

## Archive A Card

```bash
curl -s --request PUT "$TRELLO_API_URL/1/cards/{cardId}" \
  --data-urlencode "key=$TRELLO_API_KEY" \
  --data-urlencode "token=$TRELLO_TOKEN" \
  --data-urlencode "closed=true"
```

## Guardrails

- Prefer read operations first so you confirm the exact IDs before mutating anything.
- Never print `TRELLO_TOKEN` in logs or chat output.
- Avoid bulk mutations unless the user explicitly asked for them.
