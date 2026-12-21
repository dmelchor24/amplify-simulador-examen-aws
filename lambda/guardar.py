import hashlib
import json
import logging
import os
import re
import uuid
from datetime import datetime

import boto3
from boto3.dynamodb.conditions import Attr, Key

# ---------------------------------------------------------------------------
# Inicialización
# ---------------------------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ["TABLE_NAME"]
table = boto3.resource("dynamodb").Table(TABLE_NAME)

ALLOWED_ORIGINS = {
    o.strip()
    for o in os.environ.get("ALLOWED_ORIGINS", "").split(";")
    if o.strip()
}

# Se rellena en cada invocación según el origen de la petición.
CORS_HEADERS = {}

def _cors_headers(event: dict) -> dict:
    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Headers": "Content-Type,X-User-Id",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Vary": "Origin",
    }
    origin = (event.get("headers") or {}).get("origin", "")
    if origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin
    return headers

MAX_ITEMS = 20          # preguntas por examen
MAX_SESSIONS = 500      # sesiones por usuario
DOMAIN_IDS = {"d1", "d2", "d3", "d4", "d5"}
DIFFICULTIES = {"easy", "medium", "hard"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$")

# Atributo -> longitud máxima permitida (ítems de pregunta)
FIELDS = {
    "dominio": 100,
    "nivel": 20,
    "servicio": 100,
    "pregunta": 2000,
    "respuesta_correcta": 1000,
    "tu_respuesta": 1000,
    "explicacion": 4000,
}

# Modelo de datos (una sola tabla, PK/SK):
#   PK = USER#<sha256(userId)>
#   SK = SESSION#<fecha ISO>            -> resumen de la sesión
#   SK = Q#<fecha ISO>#<nn>             -> una pregunta del examen


# ---------------------------------------------------------------------------
# Handler principal
# ---------------------------------------------------------------------------
def lambda_handler(event: dict, context) -> dict:
    global CORS_HEADERS
    CORS_HEADERS = _cors_headers(event)
    method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("http", {}).get("method", "")
    )
    if method == "OPTIONS":
        return {"statusCode": 200, "headers": CORS_HEADERS, "body": ""}

    try:
        if method == "POST":
            return _save(event)
        if method == "GET":
            return _list(event)
        return _response(405, {"error": "Método no permitido."})
    except ValueError as e:
        logger.warning("Solicitud inválida: %s", str(e))
        return _response(400, {"error": str(e)})
    except Exception:
        logger.exception("Error inesperado")
        return _response(500, {"error": "Error interno del servidor. Intenta nuevamente."})


# ---------------------------------------------------------------------------
# POST: guarda la sesión y, si vienen, las preguntas del examen
# ---------------------------------------------------------------------------
def _save(event: dict) -> dict:
    body = _parse_body(event)
    pk = _partition_key(body.get("userId"))
    session = _validate_session(body.get("session"))
    items = _validate_items(body.get("items"))

    if _count_sessions(pk) >= MAX_SESSIONS:
        raise ValueError(f"Se alcanzó el máximo de {MAX_SESSIONS} sesiones.")

    date = session["date"]
    with table.batch_writer(overwrite_by_pkeys=["PK", "SK"]) as batch:
        batch.put_item(Item={"PK": pk, "SK": f"SESSION#{date}", **session})
        for n, item in enumerate(items, start=1):
            batch.put_item(Item={"PK": pk, "SK": f"Q#{date}#{n:02d}", **item})

    logger.info("Sesión guardada: %d preguntas en %s", len(items), TABLE_NAME)
    return _response(200, {"saved": len(items)})


# ---------------------------------------------------------------------------
# GET: devuelve las sesiones de TODOS los usuarios de la tabla (sin Cognito
# no hay más usuarios; cada despliegue/origen genera un UUID distinto)
# ---------------------------------------------------------------------------
def _list(event: dict) -> dict:
    sessions, start = [], None
    while True:
        kwargs = {"FilterExpression": Attr("SK").begins_with("SESSION#")}
        if start:
            kwargs["ExclusiveStartKey"] = start
        res = table.scan(**kwargs)
        for it in res["Items"]:
            sessions.append({
                "date": it["date"],
                "domainId": it["domainId"],
                "difficulty": it["difficulty"],
                "score": int(it["score"]),
                "total": int(it["total"]),
                "correct": int(it["correct"]),
            })
        start = res.get("LastEvaluatedKey")
        if not start:
            break
    sessions.sort(key=lambda x: x["date"])
    return _response(200, {"sessions": sessions})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _partition_key(user_id) -> str:
    """UUID recibido del cliente -> clave de partición (se guarda solo su hash)."""
    try:
        parsed = uuid.UUID(str(user_id))
    except ValueError:
        raise ValueError("'userId' no es válido.")
    return "USER#" + hashlib.sha256(str(parsed).encode()).hexdigest()


def _count_sessions(pk: str) -> int:
    res = table.query(
        KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with("SESSION#"),
        Select="COUNT",
    )
    return res["Count"]


def _validate_session(raw) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("'session' debe ser un objeto.")
    date = raw.get("date")
    if not isinstance(date, str) or not DATE_RE.match(date):
        raise ValueError("'session.date' debe ser una fecha ISO en UTC (…Z).")
    try:
        datetime.fromisoformat(date.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("'session.date' no es una fecha válida.")
    if raw.get("domainId") not in DOMAIN_IDS:
        raise ValueError("'session.domainId' no es válido.")
    if raw.get("difficulty") not in DIFFICULTIES:
        raise ValueError("'session.difficulty' no es válido.")
    total, correct, score = raw.get("total"), raw.get("correct"), raw.get("score")
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (total, correct, score)):
        raise ValueError("'total', 'correct' y 'score' deben ser enteros.")
    if not 1 <= total <= MAX_ITEMS or not 0 <= correct <= total or not 0 <= score <= 100:
        raise ValueError("'total', 'correct' o 'score' fuera de rango.")
    return {
        "date": date,
        "domainId": raw["domainId"],
        "difficulty": raw["difficulty"],
        "score": score,
        "total": total,
        "correct": correct,
    }


def _validate_items(raw) -> list:
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
        raise ValueError(f"'items' debe ser una lista de hasta {MAX_ITEMS} elementos.")
    items = []
    for n, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"El ítem {n} no es un objeto.")
        item = {}
        for field, max_len in FIELDS.items():
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"El ítem {n} no tiene '{field}' válido.")
            if len(value) > max_len:
                raise ValueError(f"El campo '{field}' del ítem {n} supera {max_len} caracteres.")
            item[field] = value
        items.append(item)
    return items


def _parse_body(event: dict) -> dict:
    body = event.get("body", "{}")
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except json.JSONDecodeError:
            raise ValueError("El body de la solicitud no es un JSON válido.")
    if not isinstance(body, dict):
        raise ValueError("El body debe ser un objeto JSON.")
    return body


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, ensure_ascii=False),
    }
