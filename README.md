## Modelo de datos de Cassandra

Creamos una tabla para cada consulta del parque eólico. La clave de partición indica qué filas se guardan juntas. Las columnas de agrupación distinguen las filas de cada partición y determinan su orden.

| Consulta | Tabla | Clave de partición | Columnas de agrupación | Filas por partición al cabo de un año |
| --- | --- | --- | --- | --- |
| Lecturas de un aerogenerador en un día | `lecturas_por_aeroxerador_dia` | `aeroxerador_id` y `dia` reúnen las lecturas de una máquina en un día | `data_hora` distingue cada lectura y las ordena de la más reciente a la más antigua | Hasta 144, a razón de 6 lecturas por hora durante 24 horas |
| Energía diaria de un aerogenerador | `potencia_por_aeroxerador_dia` | `aeroxerador_id` y `dia` reúnen las potencias que se necesitan para el cálculo | `data_hora` distingue cada lectura del día | Hasta 144, una por cada lectura |
| Alarmas del parque en un día | `alarmas_por_dia` | `dia` reúne las alarmas de todo el parque en esa fecha | `data_hora` ordena las alarmas de la más antigua a la más reciente y `aeroxerador_id` distingue las que coinciden en el tiempo | Hasta 1.728 en teoría (12 × 144). Con un 1 % de alarmas se esperan unas 17 al día |
| Última lectura de cada aerogenerador | `ultimas_lecturas_por_parque` | `parque_id` reúne las últimas lecturas de todo el parque | `aeroxerador_id` identifica una sola fila por aerogenerador | Hasta 12 en Monte Brañas. La fila se actualiza cuando llega una lectura más reciente |

La energía diaria en kWh se obtiene sumando las potencias en kW y dividiendo entre 6, porque cada lectura representa 10 minutos. Las tablas que usan `dia` crean nuevas particiones para nuevas fechas, de modo que las particiones de días anteriores conservan su tamaño.

### Tipos de los campos en CQL

| Tipo CQL | Campos | Qué guardan |
| --- | --- | --- |
| `text` | `aeroxerador_id`, `estado` | Identificador del aerogenerador y estado (`ok`, `alarma` o `parado`) |
| `timestamp` | `data_hora` | Fecha y hora de la lectura |
| `int` | `direccion_graos` | Dirección del viento en grados enteros |
| `decimal` | `vento_ms`, `potencia_kw`, `rotor_rpm`, `temp_xerador_c` | Medidas con un decimal |

Añadimos `dia` (`date`), que se obtiene de `data_hora`, y `parque_id` (`text`), que identifica el parque.
