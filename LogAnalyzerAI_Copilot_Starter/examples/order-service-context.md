# Contexto técnico — order-service

## 1. Qué es
`order-service` es un microservicio **Spring Boot 3 (Java 17)** que recibe pedidos de una tienda online, aplica descuentos, cobra contra una pasarela de pago externa y guarda el pedido en PostgreSQL.

- Versión desplegada: **1.4.2**
- Puerto: 8080
- Entorno: PRE (tráfico de pruebas, ~5-10 pedidos/minuto)

## 2. Flujo principal: `POST /api/v1/orders`
1. `OrderController.create` recibe la petición.
2. `OrderService.createOrder` abre transacción (`@Transactional`).
3. `DiscountService.applyCoupon` aplica el cupón si viene informado.
4. `PaymentClient` llama a la pasarela externa **PayGate** (HTTP síncrono).
5. Si el pago es OK → pedido `CONFIRMED` y commit.
6. Errores no controlados → `GlobalExceptionHandler` devuelve 500/503.

> Importante: la llamada a PayGate se hace **dentro de la transacción**, por lo que la conexión a BD queda ocupada mientras se espera al pago.

## 3. Dependencias
| Dependencia | Uso | Notas |
|---|---|---|
| PostgreSQL 15 | Persistencia de pedidos | Pool HikariCP |
| PayGate (externo) | Autorización de pagos | SLA declarado: p95 < 500 ms |
| StockSyncJob | Job programado cada 20 min | Sincroniza stock; no afecta al flujo de pedidos |

## 4. Configuración relevante
| Propiedad | Valor |
|---|---|
| `spring.datasource.hikari.maximum-pool-size` | 20 |
| `spring.datasource.hikari.connection-timeout` | 30000 ms |
| `paygate.client.read-timeout` | 5000 ms |
| `paygate.client.max-attempts` | 3 (sin backoff) |
| `spring.jpa.open-in-view` | true (por defecto) |

## 5. Incidencias conocidas
- **Warning de `open-in-view`** al arrancar: conocido y aceptado, no es causa de errores.
- **Cupones sin código**: el front a veces envía `coupon: {}` vacío. Hay un ticket abierto pero no se ha confirmado que provoque fallos.
- PayGate tuvo un mantenimiento programado el **02/12/2026 entre 10:15 y 11:00**, sin confirmación de si afectó a PRE.

## 6. Qué me interesa del análisis
- ¿Qué causó los **HTTP 503** de la mañana del 02/12?
- ¿Hay relación entre los timeouts de PayGate y los errores de conexión a BD?
- ¿Los `NullPointerException` son un problema aparte o parte del mismo incidente?
- Recomendaciones concretas de configuración o código.

## 7. Glosario
- **PayGate**: pasarela de pago externa.
- **SKU**: identificador de producto en stock.
