#!/usr/bin/env bash
# Сценарий дискреционного доступа через curl. Запуск: ./demo.sh  (проект уже поднят: docker compose up)
set -u
API="${API:-http://localhost:8000/api}"
PASS='Str0ng!Pass'
SUF=$(date +%s | tail -c 5)

show() { printf '%-58s -> HTTP %s\n' "$1" "$2"; }
call() { # метод путь токен [тело]
  curl -s -o /tmp/demo_body -w '%{http_code}' -X "$1" "$API$2" -H "Authorization: Bearer $3" -H 'Content-Type: application/json' ${4:+-d "$4"}
}
login() { curl -s -X POST "$API/login" -H 'Content-Type: application/json' -d "{\"login\":\"$1\",\"password\":\"$PASS\"}" | sed -E 's/.*"access_token":"([^"]+)".*/\1/'; }

A="owner$SUF"; B="reader$SUF"; C="guest$SUF"
echo "== 1. Регистрация трёх пользователей"
for u in "$A" "$B" "$C"; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$API/register" -H 'Content-Type: application/json' -d "{\"login\":\"$u\",\"password\":\"$PASS\"}")
  show "POST /register $u" "$code"
done
TA=$(login "$A"); TB=$(login "$B"); TC=$(login "$C")

echo "== 2. Владелец $A создаёт ресурс"
curl -s -X POST "$API/resources" -H "Authorization: Bearer $TA" -H 'Content-Type: application/json' -d '{"title":"Отчёт по ЛР4","content":"секретный текст"}' >/tmp/demo_body
RID=$(sed -E 's/.*"id":([0-9]+).*/\1/' /tmp/demo_body)
show "POST /resources (владелец $A)" 201

echo "== 3. До выдачи прав $B и $C получают отказ"
show "GET /resources/$RID ($B, прав нет)" "$(call GET /resources/$RID "$TB")"
show "GET /resources/$RID ($C, прав нет)" "$(call GET /resources/$RID "$TC")"

echo "== 4. Владелец выдаёт $B право read"
show "PUT /resources/$RID/permissions ($A -> $B: read)" "$(call PUT /resources/$RID/permissions "$TA" "{\"login\":\"$B\",\"can_read\":true,\"can_update\":false,\"can_delete\":false}")"
show "GET /resources/$RID ($B, read)" "$(call GET /resources/$RID "$TB")"
show "PUT /resources/$RID ($B, update не выдан)" "$(call PUT /resources/$RID "$TB" '{"title":"x","content":"y"}')"
show "PUT /resources/$RID/permissions ($B пытается выдать $C)" "$(call PUT /resources/$RID/permissions "$TB" "{\"login\":\"$C\",\"can_read\":true,\"can_update\":false,\"can_delete\":false}")"
show "GET /resources/$RID ($C, прав нет)" "$(call GET /resources/$RID "$TC")"

echo "== 5. Владелец отзывает право"
show "DELETE /resources/$RID/permissions/$B ($A)" "$(call DELETE /resources/$RID/permissions/$B "$TA")"
show "GET /resources/$RID ($B после отзыва)" "$(call GET /resources/$RID "$TB")"
