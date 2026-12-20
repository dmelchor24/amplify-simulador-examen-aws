import json
import logging
import os
import boto3

# ---------------------------------------------------------------------------
# Inicialización
# ---------------------------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

BEDROCK_REGION = os.environ.get("BEDROCK_REGION", "us-east-1")
BEDROCK_MODEL  = os.environ.get("BEDROCK_MODEL", "us.amazon.nova-lite-v1:0")

bedrock = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)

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
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Vary": "Origin",
    }
    origin = (event.get("headers") or {}).get("origin", "")
    if origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin
    return headers

# ---------------------------------------------------------------------------
# Dominios de la certificación AWS Certified Solutions Architect – Associate (SAA-C03)
# Pesos oficiales: D1 30% · D2 26% · D3 24% · D4 20%
# Fuente: AWS Certified Solutions Architect – Associate Exam Guide (SAA-C03)
# ---------------------------------------------------------------------------
DOMAINS = {
    "d1": {
        "label": "Dominio 1",
        "title": "Diseño de Arquitecturas Seguras (30%)",
        "topics": [
            # 1.1 Acceso seguro a los recursos de AWS
            "IAM: usuarios, grupos, roles y políticas; diseño de modelos de autorización flexibles",
            "IAM Identity Center: SSO centralizado en múltiples cuentas de AWS",
            "MFA aplicado a usuarios IAM y usuario root como práctica de seguridad",
            "Acceso entre cuentas con IAM Roles + STS (role switching y patrones cross-account)",
            "AWS Organizations y Service Control Policies (SCPs) para estrategia de seguridad multi-cuenta",
            "AWS Control Tower: automatización de landing zones y guardrails entre cuentas",
            "Políticas basadas en recursos vs políticas basadas en identidad: cuándo usar cada una",
            "Federación de identidades: AWS Directory Service + roles IAM para identidades externas",
            "Principio de menor privilegio: conceder solo los permisos mínimos necesarios",
            "Shared Responsibility Model: AWS protege la nube, el cliente protege lo que hay en ella",
            # 1.2 Protección de cargas de trabajo y aplicaciones
            "Arquitectura de VPC: security groups, route tables, NACLs, NAT gateways",
            "Segmentación de subredes públicas y privadas",
            "AWS Shield: protección contra DDoS (Standard gratuito, Advanced de pago)",
            "AWS WAF: Web Application Firewall de capa 7 (SQL injection, XSS)",
            "AWS Secrets Manager: rotación, gestión y recuperación de secretos (credenciales DB, API keys)",
            "Amazon Cognito: autenticación de usuarios para aplicaciones web/móviles",
            "AWS GuardDuty: detección de amenazas con ML sobre logs y eventos",
            "Amazon Macie: descubrimiento y protección de datos sensibles (PII) en S3",
            "VPN: Site-to-Site VPN y Client VPN para conectividad cifrada",
            "AWS Direct Connect: conexión de red privada dedicada a AWS",
            # 1.3 Controles de seguridad de datos
            "AWS KMS: creación, rotación y control de claves para cifrado en reposo",
            "AWS Certificate Manager (ACM): TLS/SSL para cifrado en tránsito",
            "AWS CloudHSM: módulo de seguridad de hardware para control de claves del cliente",
            "Clasificación de datos por sensibilidad para aplicar controles apropiados",
            "S3 Versioning y MFA Delete: protección de objetos contra borrado accidental",
            "Backup y replicación de datos: point-in-time recovery, cross-region replication",
            "Políticas de ciclo de vida de datos: gestión de retención y expiración en reposo",
            "Cumplimiento normativo: alinear servicios de AWS a requisitos regulatorios (GDPR, HIPAA, SOC)",
        ],
    },
    "d2": {
        "label": "Dominio 2",
        "title": "Diseño de Arquitecturas Resilientes (26%)",
        "topics": [
            # 2.1 Arquitecturas escalables y débilmente acopladas
            "Amazon SQS: desacoplamiento de componentes con colas de mensajes (Standard y FIFO)",
            "Amazon SNS: mensajería pub/sub para patrones fan-out",
            "Amazon EventBridge: enrutamiento de eventos entre servicios AWS y apps SaaS",
            "AWS Step Functions: orquestación de flujos de trabajo para aplicaciones distribuidas",
            "API Gateway: creación, publicación y gestión de APIs REST/HTTP/WebSocket",
            "Amazon AppFlow: integración de datos gestionada entre apps SaaS y AWS",
            "AWS AppSync: servicio gestionado de API GraphQL",
            "Patrones serverless: Lambda + API Gateway + SQS/SNS para diseño orientado a eventos",
            "Microservicios: cargas de trabajo stateless vs stateful y escalado independiente de componentes",
            "Estrategias de caché: reducir carga y saber cuándo usar caché vs lectura directa",
            "Escalado horizontal (scale out) vs escalado vertical (scale up)",
            "Load Balancers: ALB (capa 7), NLB (capa 4), GLB (capa 3/4 para appliances)",
            "Amazon MQ: broker de mensajes gestionado (ActiveMQ/RabbitMQ) para migraciones",
            "Arquitecturas multi-capa: capas web/app/base de datos con roles diferenciados",
            "CDN y aceleradores de edge: CloudFront para caché, Global Accelerator para rendimiento de enrutamiento",
            # 2.2 Arquitecturas de alta disponibilidad y tolerantes a fallos
            "Availability Zones: desplegar en ≥2 AZs para alta disponibilidad",
            "AWS Regions: elegir regiones por latencia, cumplimiento y redundancia",
            "Estrategias de Disaster Recovery: Backup & Restore → Pilot Light → Warm Standby → Active-Active",
            "RPO/RTO: Recovery Point Objective (tolerancia a pérdida de datos) vs Recovery Time Objective (tolerancia a caída)",
            "Amazon Route 53: DNS con health checks, failover routing, latency-based routing",
            "RDS Proxy: conexiones de BD agrupadas para Lambda y apps de alta concurrencia",
            "Patrones de diseño distribuido: retry con backoff, circuit breaker, bulkhead",
            "Service Quotas y throttling: planificar límites en entornos standby",
            "AWS X-Ray: trazado distribuido para visibilidad de cargas de trabajo",
            "Infraestructura inmutable: reemplazar en lugar de parchear para garantizar consistencia",
            "Auto Scaling: EC2 Auto Scaling + AWS Auto Scaling para capacidad elástica",
            "Durabilidad de almacenamiento: S3 (11 nueves), EBS (99.999%), elegir el tier apropiado",
        ],
    },
    "d3": {
        "label": "Dominio 3",
        "title": "Diseño de Arquitecturas de Alto Rendimiento (24%)",
        "topics": [
            # 3.1 Soluciones de almacenamiento
            "Amazon S3: almacenamiento de objetos escalable y durable, políticas de ciclo de vida",
            "Amazon EBS: almacenamiento de bloques para EC2: SSD (gp3, io2) o HDD (st1, sc1)",
            "Amazon EFS: NFS gestionado, almacenamiento de archivos compartido para Linux",
            "Amazon FSx: sistemas de archivos gestionados: Windows (SMB), Lustre (HPC), NetApp, OpenZFS",
            "AWS Storage Gateway: almacenamiento híbrido (file, volume, tape gateway)",
            "Tipos de almacenamiento: objeto vs archivo vs bloque; diferencias de rendimiento y casos de uso",
            "Clases de almacenamiento de S3: Standard, Intelligent-Tiering, IA, Glacier, Glacier Deep Archive",
            # 3.2 Soluciones de cómputo
            "Amazon EC2: elegir tipo/familia de instancia según la carga de trabajo",
            "EC2 Auto Scaling: añadir/eliminar instancias automáticamente según la demanda",
            "AWS Lambda: funciones serverless orientadas a eventos, escalado a cero",
            "AWS Fargate: contenedores serverless sin gestionar EC2",
            "Amazon ECS: orquestación de contenedores en EC2 o Fargate",
            "Amazon EKS: Kubernetes gestionado (soporta Anywhere y Distro)",
            "AWS Batch: procesamiento por lotes gestionado para trabajos intensivos en cómputo",
            "Amazon EMR: big data en clusters Hadoop/Spark gestionados",
            "AWS Elastic Beanstalk: PaaS para desplegar apps web sin gestionar infraestructura",
            "AWS Outposts: infraestructura de AWS on-premises (híbrido)",
            "AWS Wavelength: desplegar cargas de trabajo en el edge de redes 5G",
            # 3.3 Soluciones de base de datos
            "Amazon RDS: BD relacional gestionada (MySQL, PostgreSQL, SQL Server, Oracle, MariaDB)",
            "Amazon Aurora: BD relacional de alto rendimiento compatible con MySQL/PostgreSQL",
            "Aurora Serverless: escalado automático on-demand para Aurora",
            "Amazon DynamoDB: NoSQL serverless con latencia de milisegundos a cualquier escala",
            "Amazon ElastiCache: caché en memoria: Redis (datos complejos) vs Memcached (simple)",
            "Amazon Redshift: data warehouse con almacenamiento columnar para analítica",
            "Amazon DocumentDB: BD de documentos compatible con MongoDB",
            "Amazon Neptune: BD de grafos para datos conectados (grafos sociales, fraude)",
            "Amazon Keyspaces: servicio compatible con Apache Cassandra",
            "Read Replicas: descargar tráfico de lectura y cuándo usarlas vs Multi-AZ",
            "Patrones de caché: cache-aside, write-through, estrategias TTL",
            "Capacity planning de BD: Capacity Units (DynamoDB), Provisioned IOPS, sizing de instancias",
            # 3.4 Arquitecturas de red
            "Amazon VPC: red virtual aislada: subnets, route tables, IGW, NAT",
            "Amazon CloudFront: CDN para cachear contenido en edge locations globales",
            "AWS Global Accelerator: enrutar usuarios a endpoints óptimos usando la red global de AWS",
            "Elastic Load Balancing: ALB (HTTP/S), NLB (TCP/UDP), GLB (appliances)",
            "AWS Direct Connect: línea privada dedicada a AWS (rendimiento predecible)",
            "AWS Transit Gateway: hub-and-spoke para conectar múltiples VPCs y redes on-prem",
            "VPC Peering: conectividad directa VPC-a-VPC (sin enrutamiento transitivo)",
            "AWS PrivateLink: acceso privado a servicios AWS y de terceros",
            "Amazon Route 53: políticas de enrutamiento (simple, weighted, latency, failover, geolocation)",
            "Topología de red: global, híbrida, multi-capa y diseño para escalar",
            # 3.5 Ingesta y transformación de datos
            "Amazon Kinesis: streaming de datos en tiempo real (Data Streams, Data Firehose, Video Streams)",
            "Amazon Data Firehose: cargar datos de streaming a S3, Redshift, OpenSearch",
            "AWS Glue: ETL serverless para transformar y catalogar datos",
            "Amazon Athena: consultas SQL serverless sobre datos en S3",
            "AWS Lake Formation: construir, asegurar y gestionar data lakes en S3",
            "Amazon MSK: Apache Kafka gestionado para pipelines de streaming",
            "AWS DataSync: automatizar transferencia de datos entre on-prem y almacenamiento AWS",
            "AWS Transfer Family: SFTP/FTPS/FTP gestionado hacia S3 o EFS",
            "Amazon OpenSearch: búsqueda y analítica (soporta vector similarity para RAG)",
        ],
    },
    "d4": {
        "label": "Dominio 4",
        "title": "Diseño de Arquitecturas Optimizadas en Costos (20%)",
        "topics": [
            # 4.1 Almacenamiento optimizado en costos
            "Clases de almacenamiento de S3: elegir según frecuencia de acceso; Glacier para archivo",
            "S3 Lifecycle Policies: automatizar transiciones entre clases de almacenamiento",
            "S3 Intelligent-Tiering: mover objetos automáticamente entre tiers según patrones de acceso",
            "Tipos de volumen EBS: gp3 vs io2 vs st1 vs sc1; ajustar a IOPS y necesidades de costo",
            "Requester Pays: el solicitante paga el costo de transferencia, no el dueño del bucket",
            "Gestión del ciclo de vida de datos: retener solo lo necesario, expirar o archivar el resto",
            "Almacenamiento híbrido: DataSync, Transfer Family, Storage Gateway para reducir costo on-prem",
            "Estrategia de backup: equilibrar necesidades de recuperación con costo (snapshots, replicación)",
            # 4.2 Cómputo optimizado en costos
            "Instancias On-Demand: pago por uso, máxima flexibilidad y mayor costo por hora",
            "Reserved Instances: compromiso de 1 o 3 años, hasta 72% de ahorro",
            "Savings Plans: compromiso flexible (Compute, EC2, SageMaker)",
            "Spot Instances: hasta 90% de ahorro para cargas tolerantes a fallos/interrumpibles",
            "AWS Compute Optimizer: recomendaciones con ML para right-sizing de EC2, Lambda, EBS",
            "AWS Serverless Application Repository: apps serverless preconstruidas para reducir costo de build",
            "EC2 Hibernation: guardar estado de instancia en EBS, reanudar sin reinicio completo",
            "Containerización: ECS/EKS/Fargate para mayor densidad y eficiencia de costo",
            "Familias de instancias: propósito general, optimizadas para cómputo, memoria, almacenamiento",
            "VMware Cloud on AWS: extender cargas VMware a AWS sin refactorizar",
            # 4.3 Bases de datos optimizadas en costos
            "DynamoDB On-Demand vs Provisioned: on-demand para impredecible; provisioned para predecible y más barato",
            "Aurora Serverless: pagar por ACU-hour, ideal para cargas intermitentes",
            "RDS Reserved Instances: comprometerse a 1 o 3 años para ahorros significativos",
            "Read Replicas: descargar lecturas para reducir carga y costo de la BD primaria",
            "Políticas de snapshot de BD: equilibrar frecuencia vs costo de almacenamiento",
            "Caché con ElastiCache: reducir carga de consultas a BD y costo",
            "Políticas de retención de datos: definir cuánto conservar: archivar vs eliminar",
            "Right-sizing de instancias de BD: no sobreaprovisionar, usar métricas para guiar el sizing",
            # 4.4 Arquitecturas de red optimizadas en costos
            "NAT Gateway vs NAT Instance: NAT Gateway escala solo pero cuesta más; NAT Instance más barato con bajo tráfico",
            "VPC Endpoints: eliminar costos de NAT para S3/DynamoDB; usar Gateway Endpoints (gratis)",
            "Direct Connect vs VPN: Direct Connect más caro pero predecible; VPN más barato para bajo volumen",
            "Transferencia entre regiones: aplican tarifas de egress; minimizar tráfico cross-region",
            "Tráfico intra-AZ: gratis; arquitectar para mantener tráfico dentro de la misma AZ cuando sea posible",
            "CloudFront: reducir costos de transferencia del origen con caché en edge",
            "Transit Gateway pricing: tarifas de attachment + procesamiento de datos; evaluar vs VPC peering",
            "Estrategia de throttling: usar throttling de API Gateway para controlar el sobreuso y picos de costo",
            # Herramientas de gestión de costos
            "AWS Cost Explorer: visualizar y analizar gasto histórico y pronosticar costos",
            "AWS Budgets: establecer umbrales de gasto/uso con alertas",
            "AWS Cost and Usage Report: datos de facturación granulares exportables a S3",
            "Cost Allocation Tags: etiquetar recursos para atribuir costos a equipos/proyectos",
            "AWS Trusted Advisor: verificaciones de buenas prácticas en costo, seguridad y rendimiento",
            "AWS Well-Architected Tool: revisar arquitectura contra el Well-Architected Framework",
        ],
    },
}

# ---------------------------------------------------------------------------
# Niveles de dificultad — las claves deben coincidir con DIFFICULTIES en js/config.js
# ---------------------------------------------------------------------------
DEFAULT_DIFFICULTY = "medium"
DIFFICULTIES = {
    "easy": {
        "label": "Fácil",
        "guidance": (
            "Nivel FÁCIL: preguntas sobre conceptos fundamentales y casos de uso directos. "
            "Cada pregunta debe resolverse identificando un único servicio o característica de AWS. "
            "Los distractores deben ser claramente distintos entre sí. "
            "Escenarios breves, sin restricciones combinadas."
        ),
    },
    "medium": {
        "label": "Medio",
        "guidance": (
            "Nivel MEDIO: nivel del examen real SAA-C03. Escenarios con una restricción o requisito "
            "principal (costo, disponibilidad, seguridad o rendimiento) donde hay que elegir entre "
            "dos o tres servicios o configuraciones similares."
        ),
    },
    "hard": {
        "label": "Difícil",
        "guidance": (
            "Nivel DIFÍCIL: escenarios complejos que combinan varios servicios y varias restricciones "
            "a la vez (por ejemplo costo mínimo, alta disponibilidad y cumplimiento). "
            "Los distractores deben ser plausibles y diferenciarse en detalles sutiles, como límites, "
            "tipos de almacenamiento, modelos de precios o alcance regional. "
            "Exige comparar compromisos entre alternativas válidas y elegir la más adecuada."
        ),
    },
}
# ---------------------------------------------------------------------------
# Salida estructurada (tool use)
# Se obliga al modelo a "llamar" a esta herramienta: Bedrock devuelve el input
# como objeto ya parseado, así que no hay JSON de texto que pueda romperse.
# ---------------------------------------------------------------------------
QUESTIONS_TOOL_NAME = "entregar_preguntas"
QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "q": {"type": "string", "description": "Solo el enunciado, sin las opciones."},
        "opts": {
            "type": "object",
            "properties": {k: {"type": "string"} for k in "ABCD"},
            "required": list("ABCD"),
        },
        "answer": {"type": "string", "enum": list("ABCD")},
        "service": {"type": "string", "description": "Servicio AWS principal, p. ej. Amazon S3."},
        "explanation": {"type": "string", "description": "Por qué es correcta y por qué las otras no."},
    },
    "required": ["q", "opts", "answer", "service", "explanation"],
}


def _tool_config(num_q: int) -> dict:
    return {
        "tools": [{
            "toolSpec": {
                "name": QUESTIONS_TOOL_NAME,
                "description": f"Entrega exactamente {num_q} preguntas de opción múltiple generadas.",
                "inputSchema": {"json": {
                    "type": "object",
                    "properties": {"questions": {
                        "type": "array",
                        "minItems": num_q,
                        "maxItems": num_q,
                        "items": QUESTION_SCHEMA,
                    }},
                    "required": ["questions"],
                }},
            }
        }],
        "toolChoice": {"tool": {"name": QUESTIONS_TOOL_NAME}},
    }


def _is_valid_question(q) -> bool:
    if not isinstance(q, dict):
        return False
    opts = q.get("opts")
    return (
        isinstance(q.get("q"), str) and q["q"].strip() != ""
        and isinstance(opts, dict)
        and all(isinstance(opts.get(k), str) and opts[k].strip() for k in "ABCD")
        and str(q.get("answer", "")).strip().upper()[:1] in ("A", "B", "C", "D")
    )


def _extract_questions(result: dict) -> list:
    """Devuelve las preguntas válidas del bloque toolUse de la respuesta de Bedrock."""
    for block in result.get("output", {}).get("message", {}).get("content", []):
        tool_use = block.get("toolUse")
        if tool_use and tool_use.get("name") == QUESTIONS_TOOL_NAME:
            questions = tool_use.get("input", {}).get("questions", [])
            return [q for q in questions if _is_valid_question(q)]
    return []


# ---------------------------------------------------------------------------
# Handler principal
# ---------------------------------------------------------------------------
def lambda_handler(event: dict, context) -> dict:
    global CORS_HEADERS
    CORS_HEADERS = _cors_headers(event)
    # Preflight CORS.
    # Evento de Lambda Function URL: event["requestContext"]["http"]["method"]
    http_method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("http", {}).get("method", "")
    )
    if http_method == "OPTIONS":
        return {"statusCode": 200, "headers": CORS_HEADERS, "body": ""}

    try:
        body      = _parse_body(event)
        domain_id = body.get("domainId")
        num_q     = int(body.get("numQ", 10))
        difficulty_id = body.get("difficulty", DEFAULT_DIFFICULTY)

        if not domain_id or domain_id not in DOMAINS:
            return _response(400, {"error": f"'domainId' inválido. Valores permitidos: {list(DOMAINS.keys())}"})

        if difficulty_id not in DIFFICULTIES:
            return _response(400, {"error": f"'difficulty' inválido. Valores permitidos: {list(DIFFICULTIES.keys())}"})
        difficulty = DIFFICULTIES[difficulty_id]
        num_q = max(1, min(20, num_q))

        domain = DOMAINS[domain_id]
        topics_str = "\n".join(f"- {t}" for t in domain["topics"])

        system_prompt = (
            "Eres un experto certificado en AWS y creador de exámenes de práctica para la certificación "
            "AWS Certified Solutions Architect – Associate (SAA-C03). Generas preguntas desafiantes, precisas y "
            "alineadas con el estilo del examen real de AWS.\n\n"
            "IMPORTANTE: Todas las preguntas, opciones y explicaciones deben basarse EXCLUSIVAMENTE en la "
            "documentación oficial de AWS (docs.aws.amazon.com), las guías del examen SAA-C03 publicadas por AWS, "
            "y los whitepapers oficiales de AWS (incluido el AWS Well-Architected Framework). No improvises ni "
            "inventes comportamientos, límites, precios, nombres de servicios o características que no estén "
            "documentados oficialmente por AWS. "
            "Si un concepto no está en la documentación oficial de AWS, no lo incluyas.\n\n"
            f"Entrega SIEMPRE las preguntas llamando a la herramienta `{QUESTIONS_TOOL_NAME}`."
            " En cada pregunta, `service` es el servicio AWS principal (ejemplo: Amazon S3) y"
            " `explanation` explica por qué la respuesta es correcta y por qué las otras opciones no lo son."
        )

        user_message = (
            f"Genera exactamente {num_q} preguntas de opción múltiple (A, B, C, D) para el "
            f"{domain['label']}: {domain['title']} de la certificación AWS Certified Solutions Architect – Associate.\n\n"
            f"Temas que deben cubrirse en las preguntas:\n{topics_str}\n\n"
            f"Nivel de dificultad: {difficulty['label']}.\n{difficulty['guidance']}\n\n"
            f"Requisitos:\n"
            f"- Cubre distintos temas de la lista anterior, no repitas el mismo concepto.\n"
            f"- Las preguntas deben seguir el estilo del examen real AWS (escenarios prácticos, no solo definiciones), ajustadas al nivel de dificultad indicado.\n"
            f"- Al menos el 60% de las preguntas deben presentarse como casos de uso reales: "
            f"una empresa u organización enfrenta un problema o necesidad concreta, y el candidato debe "
            f"identificar el servicio AWS, la arquitectura o el enfoque correcto para resolverlo. "
            f"Ejemplos de estructura: 'Una empresa de retail quiere...', 'Un equipo de ciencia de datos necesita...', "
            f"'Una startup de salud debe cumplir con...'. El escenario debe ser específico y realista.\n"
            f"- El resto puede incluir preguntas de concepto o comparación de servicios, pero siempre con contexto aplicado.\n"
            f"- Incluye preguntas donde el candidato debe elegir el servicio o enfoque correcto dado el escenario.\n"
            f"- La explicación debe ser clara y educativa, indicando por qué el escenario lleva a esa solución.\n"
            f"- El campo \"q\" debe contener SOLO el enunciado de la pregunta. No incluyas las opciones (A, B, C, D) dentro del enunciado; van únicamente en el campo \"opts\".\n"
            f"- Genera exactamente {num_q} preguntas."
        )

        logger.info("Generando %d preguntas para dominio=%s nivel=%s | modelId=%s", num_q, domain_id, difficulty_id, BEDROCK_MODEL)

        result = bedrock.converse(
            modelId=BEDROCK_MODEL,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_message}]}],
            inferenceConfig={"maxTokens": 8000},
            toolConfig=_tool_config(num_q),
        )
        questions = _extract_questions(result)
        logger.info(
            "Respuesta de Bedrock recibida | stopReason=%s | válidas=%d/%d",
            result.get("stopReason"), len(questions), num_q,
        )
        if not questions:
            logger.warning("Sin preguntas válidas en la respuesta: %s",
                           json.dumps(result.get("output", {}), ensure_ascii=False)[:2000])
            return _response(502, {"error": "El modelo no devolvió preguntas válidas. Intenta de nuevo."})

        # Se mantiene el contrato con el frontend: el texto del mensaje es un JSON { questions: [...] }.
        return _response(200, {
            "output": {"message": {"role": "assistant", "content": [
                {"text": json.dumps({"questions": questions[:num_q]}, ensure_ascii=False)}
            ]}},
            "stopReason": result.get("stopReason", ""),
            "usage":      result.get("usage", {}),
        })

    except bedrock.exceptions.ValidationException as e:
        logger.error("ValidationException de Bedrock: %s", str(e))
        return _response(400, {"error": f"Error de validación en Bedrock: {str(e)}"})

    except bedrock.exceptions.ThrottlingException:
        logger.warning("ThrottlingException de Bedrock")
        return _response(429, {"error": "Demasiadas solicitudes. Intenta en unos segundos."})

    except ValueError as e:
        logger.error("Error de validación del body: %s", str(e))
        return _response(400, {"error": str(e)})

    except Exception as e:
        logger.exception("Error inesperado al invocar Bedrock")
        return _response(500, {"error": "Error interno del servidor. Intenta nuevamente."})

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _parse_body(event: dict) -> dict:
    body = event.get("body", "{}")
    if isinstance(body, str):
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            raise ValueError("El body de la solicitud no es un JSON válido.")
    return body or {}

def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, ensure_ascii=False),
    }
