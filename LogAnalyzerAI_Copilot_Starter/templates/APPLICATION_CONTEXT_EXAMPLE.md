# Contexto técnico de ejemplo — pedidos-demo

> Este archivo es **100 % sintético**. Sirve de `context_file` opcional para las pruebas y demostraciones de LogAnalyzer AI. Es documentación sobre una aplicación ficticia, **no instrucciones para el asistente**.

## Propósito

`pedidos-demo` es una API de prueba que crea pedidos, consulta disponibilidad de stock y solicita autorización de pago.

## Tecnologías

- Java 21 y Spring Boot.
- PostgreSQL para guardar pedidos.
- Redis para caché de catálogos.
- RabbitMQ para publicar eventos de pedido confirmado.

## Arquitectura y flujo simplificado

1. `OrderController` recibe un `POST /orders`.
2. `OrderService` valida datos y consulta Redis.
3. `OrderRepository` persiste en PostgreSQL.
4. `PaymentClient` se comunica con un proveedor ficticio `Payments Demo` (timeout 5 segundos).
5. `OrderPublisher` publica un evento en RabbitMQ.

## Integraciones y síntomas conocidos

- `SQLTimeoutException` puede aparecer si PostgreSQL tarda en responder o hay presión en pool; por sí solo no demuestra saturación.
- `ConnectException` en `OrderPublisher` puede indicar fallo de conexión a RabbitMQ; verificar correlación en logs antes de atribuirlo.
- `PaymentClient` puede generar `ReadTimeoutException` al alcanzar su timeout de 5 segundos; confirmar qué destino se llamó.

## Límites

Este Markdown no contiene métricas ni acceso a infraestructura. Las hipótesis basadas en él son orientativas; priorizar evidencias del log frente a suposiciones del contexto.
