# Simulador de examen AWS SAA-C03 en AWS Amplify | CertParaTodos | AWS Amplify Your Ideas

**Categoría:** #ImpactoSocial #social-good · **Tipo:** Obra original

App de estudio para el examen **AWS Certified Solutions Architect – Associate (SAA-C03)**. Genera preguntas con Amazon Bedrock, permite practicar por dominio y dificultad, y guarda el historial de sesiones en DynamoDB.

Este repositorio contiene el **frontend** (HTML/CSS/JS sin framework ni build) y el **backend** (AWS SAM: Lambdas, Function URLs y DynamoDB).

---
## Demo en vivo
- Prueba la aplicación desplegada en AWS Amplify: [https://amplify-simulador-examen-aws.amplify.app/](https://amplify-simulador-examen-aws.amplify.app/)

## Video de la demo
- [Ver video en youtube](https://www.youtube.com/watch?v=_5elKUF0t1M)

## Código abierto y licencia
- El repositorio de código es **público** y cuenta con una **licencia de código abierto aprobada por la OSI** (Open Source Initiative). Licencia: [MIT](LICENSE).
---

## Arquitectura

![Diagrama de solución: el usuario accede por HTTPS al frontend estático en Amplify, que llama por Function URL a dos Lambdas (generador de preguntas con Bedrock Nova Lite y guardado de resultados en DynamoDB), cada una con su propio rol IAM de mínimo privilegio, todo desplegado con AWS SAM / CloudFormation](docs/diagrama-de-solucion.png)

```
Navegador (index.html + js/)
   ├── POST  <BEDROCK_API_URL> ──► Lambda generadora ──► Amazon Bedrock (Nova Lite)
   └── GET/POST <SAVE_API_URL> ──► Lambda de sesiones ──► DynamoDB
```
El frontend lee las URLs de las Function URLs desde `config.json` (generado en el build de Amplify) o, en local, desde `.env`.

---
## Backend: recursos que crea

Todo se define en `template.yaml` (AWS SAM) y se despliega como un solo stack de CloudFormation.

| Recurso | Tipo | Función |
|---------|------|---------|
| `GeneradorPreguntasFunction` | Lambda (Python 3.14) | Genera preguntas del examen invocando Amazon Bedrock (`us.amazon.nova-lite-v1:0`) |
| `GeneradorPreguntasFunctionUrl` | Lambda Function URL | Endpoint público `POST` del generador |
| `GuardarExamenFunction` | Lambda (Python 3.14) | Guarda (`POST`) y lista (`GET`) las sesiones de examen de un usuario en DynamoDB |
| `GuardarExamenFunctionUrl` | Lambda Function URL | Endpoint público `GET`/`POST` de sesiones |
| `ExamenTable` | DynamoDB (on-demand) | Tabla única con clave de partición `PK` y de ordenación `SK` (String). Tiene `DeletionPolicy: Retain` (ver [Modelo de datos](#modelo-de-datos)) |
| Permisos de invocación | `AWS::Lambda::Permission` | `lambda:InvokeFunctionUrl` y `lambda:InvokeFunction` (con `InvokedViaFunctionUrl`) para cada URL pública |
| Roles IAM | Generados por SAM | Uno por Lambda, con permisos mínimos (ver [Permisos IAM](#permisos-iam)) |

---

## Estructura del repositorio
```
/
├── index.html             # Página única de la app
├── css/
│   ├── styles.css         # Estilos (temas claro/oscuro)
├── js/                    # Frontend (scripts clásicos, se cargan en este orden desde index.html)
│   ├── config.js          # Dominios, dificultades y constantes
│   ├── state.js           # Estado de la app
│   ├── api.js             # Carga de configuración y llamadas al backend
│   ├── ui.js              # Helpers de interfaz
│   ├── dashboard.js       # Pantalla de inicio e historial
│   ├── quiz.js            # Flujo del examen
│   ├── theme.js           # Tema claro/oscuro
│   └── app.js             # Arranque
├── docs/
│   ├── design-system.md   # Sistema de diseño (colores, componentes, accesibilidad)
├── template.yaml          # Infraestructura como código (SAM): Lambdas, Function URLs, tabla DynamoDB, permisos
├── samconfig.toml         # Configuración de despliegue de SAM CLI (stack, región, parámetros).
├── .env                   # URLs del backend para desarrollo local.
├── lambda/
│   ├── lambda.py          # Handler del generador de preguntas (Bedrock)
│   └── guardar.py         # Handler que guarda y lista sesiones de examen en DynamoDB
```
---
## Requisitos
- Un servidor HTTP estático para correr el frontend en local (por ejemplo `python3 -m http.server`)

- [AWS CLI](https://docs.aws.amazon.com/cli/) con credenciales configuradas
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- Python 3.14 (para `sam build` local sin contenedor)
- Acceso al modelo **Amazon Nova Lite** habilitado en la consola de Amazon Bedrock

---

## Despliegue del backend

```bash
# 1. Validar el template
sam validate --lint

# 2. Construir (las Lambdas no tienen dependencias externas; boto3 viene en el runtime)
sam build

# 3. Desplegar
sam deploy
```

Para actualizar código o infraestructura, repite `sam build && sam deploy`.

Al terminar, SAM imprime los outputs del stack:

| Output | Descripción |
|--------|-------------|
| `FunctionUrl` | URL del generador de preguntas (va en `BEDROCK_API_URL` del frontend) |
| `SaveFunctionUrl` | URL de guardado de exámenes (va en `SAVE_API_URL` del frontend) |
| `LambdaFunctionName` / `LambdaFunctionArn` | Nombre y ARN de la Lambda generadora |
| `TableNameOutput` / `TableArn` | Nombre y ARN de la tabla DynamoDB |

Para consultarlos después:

```bash
aws cloudformation describe-stacks --stack-name amplify-examen-saa-c03 \
  --query "Stacks[0].Outputs" --region us-east-1
```

### Eliminar el stack

```bash
sam delete --stack-name amplify-examen-saa-c03 --region us-east-1
```

La tabla DynamoDB tiene `DeletionPolicy: Retain`, así que **no se borra** con el stack y los exámenes guardados se conservan. Si quieres eliminarla, hazlo a mano desde DynamoDB.

---

## Frontend
### Configurar las URLs
Despliega primero el backend y copia los outputs `FunctionUrl` y `SaveFunctionUrl`.

**Local:** crea un archivo `.env` en la raíz (ignorado por git):
```
BEDROCK_API_URL=<FunctionUrl>
SAVE_API_URL=<SaveFunctionUrl>
```
**Publicado (Amplify):** `js/api.js` intenta primero leer `config.json` en la raíz del sitio. El build de Amplify debe generarlo a partir de las variables de entorno `BEDROCK_API_URL` y `SAVE_API_URL`. Si no existe, usa `.env`.

### Ejecutar en local
`fetch` no funciona con `file://`, así que sirve la carpeta por HTTP:
```bash
python3 -m http.server 8000
```
Abre `http://localhost:8000`. No hay `npm install` ni paso de build.

### Identidad del usuario
No hay login. El navegador genera un UUID anónimo y lo guarda en `localStorage` (`aws_saa_user_id`), el único dato local. Si borras los datos del navegador, pierdes el acceso a tu historial.

### Constantes que deben coincidir con el backend
- `DOMAINS` y `DIFFICULTIES` en `js/config.js` usan los mismos ids que `lambda/lambda.py` (`d1`–`d5`, `easy`/`medium`/`hard`).
- `MIN_QUESTIONS`/`MAX_QUESTIONS` (1–20) coinciden con los límites de las Lambdas.

Para la guía visual del frontend, consulta [`docs/design-system.md`](docs/design-system.md).

---
## Configuración del backend

### Parámetros del template

Valores definidos en `samconfig.toml` (`parameter_overrides`):

| Parámetro | Valor en `samconfig.toml` | Default del template | Descripción |
|-----------|---------------------------|----------------------|-------------|
| `BedrockRegion` | `us-east-1` | `us-east-1` | Región donde se invoca Bedrock |
| `BedrockModel` | `us.amazon.nova-lite-v1:0` | `us.amazon.nova-lite-v1:0` | ID del modelo de Bedrock |
| `LambdaTimeout` | `29` | `29` | Timeout del generador, en segundos (10–900) |
| `LambdaMemory` | `512` | `512` | Memoria del generador, en MB (128–10240) |
| `TableName` | `amplify-examen-aws-saa` | `amplify-examen-aws-saa` | Nombre de la tabla DynamoDB |

Stack: `amplify-examen-saa-c03`. Región de despliegue: `us-east-1`.

### Variables de entorno de las Lambdas

| Lambda | Variable | Origen | Descripción |
|--------|----------|--------|-------------|
| Generador | `BEDROCK_REGION` | Parámetro `BedrockRegion` | Región del cliente de Bedrock |
| Generador | `BEDROCK_MODEL` | Parámetro `BedrockModel` | ID del modelo |
| Guardado | `TABLE_NAME` | Referencia a `ExamenTable` | Nombre de la tabla |

---

## API

El generador acepta `POST` y `OPTIONS`; el de sesiones acepta `GET`, `POST` y `OPTIONS` y la cabecera `X-User-Id`.

### Generar preguntas (`lambda/lambda.py`)

```
POST <FunctionUrl>
```

```json
{
  "domainId": "d1",
  "numQ": 10,
  "difficulty": "medium"
}
```

- `domainId`: `"d1"` a `"d5"` (`d5` = mixto, todos los dominios)
- `numQ`: entero, por defecto `10`. Los valores fuera de rango se ajustan a `1`–`20`.
- `difficulty`: `"easy"`, `"medium"` o `"hard"`. Es opcional y por defecto es `"medium"`. Un valor inválido (igual que un `domainId` inválido) devuelve `400`.

**Respuesta:** `{ "output": { "message": { "content": [{ "text": "..." }] } } }`, donde `text` es un JSON string `{ "questions": [...] }`. La Lambda obliga al modelo a usar *tool use* con un esquema JSON y valida cada pregunta. Si ninguna es válida devuelve `502`.

Dominios del examen:

| ID | Dominio | Peso |
|----|---------|------|
| d1 | Diseño de Arquitecturas Seguras | 30% |
| d2 | Diseño de Arquitecturas Resilientes | 26% |
| d3 | Diseño de Arquitecturas de Alto Rendimiento | 24% |
| d4 | Diseño de Arquitecturas Optimizadas en Costos | 20% |
| d5 | Examen Mixto (todos los dominios) | — |

Ejemplo:

```bash
curl -X POST "<FunctionUrl>" \
  -H "Content-Type: application/json" \
  -d '{"domainId":"d1","numQ":3,"difficulty":"easy"}'
```

### Sesiones de examen (`lambda/guardar.py`)

`userId` es un UUID generado por el cliente. La Lambda no guarda el UUID, solo su hash SHA-256.

**Guardar** una sesión con sus preguntas:

```
POST <SaveFunctionUrl>
```

```json
{
  "userId": "3f2b8c1e-0a5d-4e7b-9c1f-2d6a8b4e5f70",
  "session": {
    "date": "2025-01-31T18:30:00Z",
    "domainId": "d1",
    "difficulty": "medium",
    "total": 10,
    "correct": 7,
    "score": 70
  },
  "items": [
    { "dominio": "...", "nivel": "...", "servicio": "...", "pregunta": "...", "respuesta_correcta": "...", "tu_respuesta": "...", "explicacion": "..." }
  ]
}
```

- `session.date`: fecha ISO en UTC terminada en `Z`.
- `session.domainId`: `d1` a `d5`. `session.difficulty`: `easy`, `medium` o `hard`.
- `total` (1–20), `correct` (0–`total`) y `score` (0–100) son enteros.
- `items` es opcional (hasta 20 elementos). Cada campo es texto no vacío con límite de longitud: `dominio` 100, `nivel` 20, `servicio` 100, `pregunta` 2000, `respuesta_correcta` 1000, `tu_respuesta` 1000, `explicacion` 4000.
- Máximo 500 sesiones por usuario.
- **Respuesta:** `{ "saved": n }`, con `n` = número de preguntas guardadas. Un body inválido devuelve `400`.

**Listar** las sesiones de un usuario:

```
GET <SaveFunctionUrl>
X-User-Id: <userId>
```

**Respuesta:** `{ "sessions": [ { "date", "domainId", "difficulty", "score", "total", "correct" } ] }`. No incluye las preguntas.

Otros métodos devuelven `405` y los errores no controlados `500`.

---

## Modelo de datos

Tabla única con `PK` (partición) y `SK` (ordenación):

| PK | SK | Contenido |
|----|----|-----------|
| `USER#<sha256(userId)>` | `SESSION#<fecha ISO>` | Resumen de la sesión |
| `USER#<sha256(userId)>` | `Q#<fecha ISO>#<nn>` | Una pregunta del examen (`nn` = 01, 02, …) |

No cambies las claves de una tabla existente: CloudFormation la reemplazaría. Por eso la tabla usa `DeletionPolicy` y `UpdateReplacePolicy: Retain`.

---

## Permisos IAM

SAM genera los roles a partir de `Policies` en `template.yaml`.

- **Generador:** `bedrock:InvokeModel` y `bedrock:InvokeModelWithResponseStream` sobre `foundation-model/amazon.nova-lite-v1:0` y los `inference-profile/*` de la cuenta. El modelo `us.amazon.nova-lite-v1:0` es un *cross-region inference profile* que enruta entre regiones de EE.UU., por eso el ARN usa `*` en la región.
- **Guardado:** `dynamodb:PutItem`, `dynamodb:BatchWriteItem` y `dynamodb:Query` solo sobre `ExamenTable`.

---

## Seguridad

Las Function URL son públicas y sin autenticación, y CORS permite cualquier origen. Cualquiera que conozca la URL puede invocar las Lambdas, lo que genera costo de Bedrock y de DynamoDB. El `userId` funciona como único secreto de acceso a las sesiones de un usuario: quien lo conozca puede leerlas y escribirlas. Si el proyecto crece, considera `AuthType: AWS_IAM`, CloudFront con WAF, o limitar `ReservedConcurrentExecutions`, y restringir `Access-Control-Allow-Origin` al dominio del frontend.
