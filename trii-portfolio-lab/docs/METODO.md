# Cómo se mide el impacto

## Unidad de análisis

Una fila representa una posición consolidada en una fecha de corte. La moneda base es COP. La tasa indica cuántos pesos vale un dólar. El mercado de la acción y la moneda de cotización se especifican por separado. El porcentaje en USD representa moneda de valoración, no toda la exposición económica de las empresas.

Para la posición i, el valor inicial en pesos es la cantidad por el precio y por la tasa de conversión. Para una posición en COP la tasa es 1. Para una posición en USD es la tasa proporcionada. Los precios y las cantidades positivas se leen con Decimal en Python.

## Tres efectos reproducibles

Denota el valor inicial en pesos por V, la variación del mercado correspondiente por m y la variación del dólar por f. Ambas variaciones se expresan como fracciones. Toma m = 0 para caja y fondos, y f = 0 para posiciones en COP.

- Valor simulado = V × (1 + m) × (1 + f).
- Aporte del mercado = V × m.
- Aporte cambiario = V × (1 + m) × f.

La suma de los dos aportes coincide con el cambio de valor. El efecto conjunto m × f queda asignado al dólar por convención. Invertir el orden cambia la atribución, aunque se mantiene el total. Por ejemplo, una acción que gana 10 % en USD mientras USD/COP cae 8 % gana 1,2 % en COP, antes de costos.

## Caso de referencia

| Concepto | COP |
| --- | ---: |
| Acciones CO | 6.230.000 |
| Acciones US | 6.460.000 |
| Fondo CO | 1.250.000 |
| Caja COP | 900.000 |
| Caja USD expresada en pesos | 360.000 |
| Total inicial | 15.200.000 |
| Variación CO de −10 % | −623.000 |
| Variación US de −15 % | −969.000 |
| Variación de USD/COP de −10 % tras aplicar los precios | −585.100 |
| Total final | 13.022.900 |

El peso de las tres mayores posiciones se calcula sobre el valor inicial con caja y fondos incluidos. Las filas se ordenan por valor en COP. No se agregan por emisor económico ni se descomponen los fondos. El navegador usa números de coma flotante y redondea los importes visibles a pesos. Para cotejos detallados usa la salida decimal de Python.

## Límites y siguientes versiones

El simulador es determinista. Las variaciones son hipótesis elegidas por quien lo usa. No se modelan dividendos, comisiones, impuestos, spreads, liquidez, efectos del tiempo ni correlaciones. Una foto de la cartera no basta para medir retorno histórico.

| Prioridad | Entrega propuesta | Criterio para aceptarla |
| --- | --- | --- |
| 1 | Adaptador real para trii | Prueba autorizada con permisos de lectura, saldos y posiciones conciliados. Pruebas públicas solo con datos sintéticos |
| 2 | Historial de movimientos | Separar aportes, retiros, conversiones, dividendos y costos. Conciliar saldos por moneda contra extractos |
| 3 | Rendimiento personal y de la estrategia | TIR con flujos fechados y retorno ponderado por tiempo con valoraciones suficientes. Si faltan datos, indicar qué cálculo no es posible |
| 4 | Comparación con índices | Mismas fechas, monedas y política de dividendos. Referencias con licencias de uso adecuadas |
| 5 | Alertas | Fecha y hora de mercado verificadas, pruebas de cotización vencida, deduplicación y aviso de fallos |

No se prevé ejecución automática de órdenes.
