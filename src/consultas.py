import argparse
from datetime import date
from cassandra import ConsistencyLevel
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile


parser = argparse.ArgumentParser()
parser.add_argument("--aeroxerador",default="MB-01")
parser.add_argument("--dia", type=date.fromisoformat, default=date(2026, 11, 25))
args = parser.parse_args()

perfil = ExecutionProfile(consistency_level=ConsistencyLevel.QUORUM)
cluster = Cluster(
    ["cassandra1"],
    execution_profiles={EXEC_PROFILE_DEFAULT: perfil},
)
session = cluster.connect("app")

# lecturas_por_aeroxerador_dia
print(f"Aeroxerador: {args.aeroxerador} Dia: {args.dia}")
filas_1 = session.execute(
    """
    SELECT data_hora, vento_ms, direccion_graos, potencia_kw, rotor_rpm, temp_xerador_c, estado
    FROM lecturas_por_aeroxerador_dia
    WHERE aeroxerador_id = %s AND dia = %s
    """,
    (args.aeroxerador, args.dia),
)
for f in filas_1:
    print(f"{f.data_hora} | Viento: {f.vento_ms} m/s | Potencia: {f.potencia_kw} kW | Estado: {f.estado}")

# potencia_por_aeroxerador_dia
print(f"Aeroxerador: {args.aeroxerador} Dia: {args.dia}")
filas_2 = session.execute(
    """
    SELECT data_hora, potencia_kw FROM potencia_por_aeroxerador_dia
    WHERE aeroxerador_id = %s AND dia = %s
    """,
    (args.aeroxerador, args.dia),
)

# Cada lectura es cada 10 minutos y la potencia esta en kw 
lectura_en_horas= 10/60
enerxia_total= 0
for f in filas_2:
    enerxia_total += (float(f.potencia_kw) * lectura_en_horas)

print(f"Enerxía total é {enerxia_total}")


# alarmas_por_dia
print(f"Dia: {args.dia}")
filas_3 = session.execute(
    """
    SELECT data_hora, aeroxerador_id, temp_xerador_c, vento_ms, potencia_kw FROM alarmas_por_dia
    WHERE dia = %s
    """,
    (args.dia,),
)
for f in filas_3:
    print(f"{f.data_hora} | {f.aeroxerador_id} | Temp: {f.temp_xerador_c} °C | Potencia: {f.potencia_kw} kW")

# ultimas_lecturas_por_parque
print(f"Parque: Monte Brañas")

filas_4 = session.execute(
    """
    SELECT aeroxerador_id,data_hora, vento_ms, direccion_graos, potencia_kw, rotor_rpm,temp_xerador_c,estado FROM ultimas_lecturas_por_parque
    WHERE parque_id = %s
    """,
    ("Monte Brañas",),
)
for f in filas_4:
    print(f"{f.aeroxerador_id} | {f.data_hora} | Viento: {f.vento_ms} m/s | Potencia: {f.potencia_kw} kW | Estado: {f.estado}")

cluster.shutdown()
