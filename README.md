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

## Niveles de consistencia y pruebas de fallo

Elegimos `QUORUM` para escribir y leer tanto lecturas como alarmas. El keyspace `app` tiene tres réplicas en `dc1`. `QUORUM` requiere dos respuestas, así que las operaciones pueden funcionar con un nodo caído. Una lectura y una escritura hechas con `QUORUM` tienen al menos una réplica en común.

Probamos la misma lectura de `MB-01` del `2026-11-30` desde Python, con un dato de prueba cargado en el clúster local.

### Prueba 1. Lectura con `QUORUM` y un nodo parado

Paramos `cassandra3`. `nodetool status` mostró dos nodos en marcha. La lectura funcionó porque `QUORUM` necesitaba dos réplicas y las dos estaban disponibles.

```text
Resultado: lectura encontrada a las 2026-11-30 08:10:00
Potencia: 600.0 kW
```

### Prueba 2. Lectura con `ALL` y dos nodos parados

Paramos también `cassandra2`. Solo quedó `cassandra1` en marcha. La lectura falló porque `ALL` necesitaba tres réplicas y solo había una disponible.

```text
Resultado: Unavailable
Réplicas necesarias: 3
Réplicas disponibles: 1
```

Al terminar, arrancamos `cassandra2` y `cassandra3` y comprobamos que los tres nodos aparecían como `UN`.

### Cómo ejecutar el script de pruebas

Desde un contenedor en la misma red que `cassandra1`, con `cassandra-driver` instalado y en la carpeta que contiene el script, ejecuta:

```bash
python pruebas_fallo.py MB-01 2026-11-30 QUORUM
```

Usa un aerogenerador y una fecha con datos cargados. Para la segunda prueba, conserva esos argumentos y cambia `QUORUM` por `ALL`.

## Carga de datos y consultas

Los scripts de la aplicación se encuentran en `src/` y se ejecutan desde el contenedor `app`, que comparte la red interna del clúster y dispone de `cassandra-driver`.

### 1. Arrancar el clúster y crear el esquema

Levanta los tres nodos de Cassandra junto con el contenedor de Python y aplica los ficheros CQL:

```bash
docker compose --profile app up -d
docker compose exec cassandra1 cqlsh -f /cql/esquema.cql
docker compose exec cassandra1 cqlsh -k app -f /cql/tablas.cql
```

### 2. Cargar las lecturas (`src/carga.py`)

El cargador utiliza `xera_lecturas` para generar los registros reproducibles del parque `Monte Brañas` y los inserta de forma desnormalizada en las cuatro tablas (filtrando únicamente las filas con `estado == "alarma"` para `alarmas_por_dia`):

```bash
docker compose exec app python carga.py
````

### 3. Ejecutar las consultas (`src/consultas.py`)

Lanza las cuatro consultas definidas en el modelo sobre un aerogenerador y una fecha concreta.

```bash
docker compose exec app python consultas.py

```

## Recuperación de un nodo caído (apartado 4.3.4)

Con los tres nodos activos, cargamos los datos del 23 al 29 de noviembre de
2026. Para `MB-01`, el recuento del día 29 devolvió 144 lecturas y el del
día 30 devolvió 0.

Paramos `cassandra3`. `nodetool status` mostró ese nodo en `DN` y los otros
dos en `UN`. Cargamos solo el 30 de noviembre con semilla 42 y con
`LOCAL_ONE`, el nivel por defecto del cargador en esta prueba.

```bash
docker compose exec app python -B carga.py --inicio 2026-11-30 --dias 1 --semente 42
```

El cargador devolvió `Terminada la carga`. Volvimos a arrancar `cassandra3`
sin repetir la carga. El log de `cassandra2` registró `Finished hinted handoff`
con destino `172.18.0.5:7000`, la dirección de `cassandra3`. Cassandra guardó
las escrituras pendientes para la réplica caída y las reenvió cuando volvió
al clúster.

Para comprobar la copia de `cassandra3`, paramos temporalmente `cassandra1`
y `cassandra2`. Desde Python en el contenedor `app`, consultamos con
consistencia `ONE` las 12 particiones del día 30 en
`lecturas_por_aeroxerador_dia`. Como `cassandra3` era el único nodo activo,
el recuento salió de su propia copia.

```text
MB-01 a MB-12: 144 lecturas por aerogenerador
OK: cassandra3 devuelve 1728 lecturas del 2026-11-30.
```

Al finalizar, arrancamos los otros dos nodos y confirmamos con
`nodetool status` que los tres volvieron a `UN`.
