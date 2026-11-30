import argparse
from datetime import date
from cassandra import ConsistencyLevel
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile

from xera_lecturas import xera_lecturas

parser = argparse.ArgumentParser()
parser.add_argument("--inicio", type=date.fromisoformat, default=date(2026, 11, 23))
parser.add_argument("--dias", type=int, default=7)
parser.add_argument("--semente", type=int, default=42)
args = parser.parse_args()

perfil = ExecutionProfile(consistency_level=ConsistencyLevel.QUORUM)
cluster = Cluster(
    ["cassandra1"],
    execution_profiles={EXEC_PROFILE_DEFAULT: perfil},
)
session = cluster.connect("app")


lecturas = xera_lecturas(args.inicio, dias=args.dias, semente=args.semente)

for l in lecturas:
    # lecturas_por_aeroxerador_dia
    dia = l["data_hora"].date()

    session.execute("""
        INSERT INTO lecturas_por_aeroxerador_dia 
        (aeroxerador_id,dia, data_hora,vento_ms,direccion_graos,potencia_kw,rotor_rpm,temp_xerador_c,estado) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """,(l["aeroxerador_id"], dia, l["data_hora"], l["vento_ms"], l["direccion_graos"],
         l["potencia_kw"], l["rotor_rpm"], l["temp_xerador_c"], l["estado"]))

    # potencia_por_aeroxerador_dia

    session.execute("""
    INSERT INTO potencia_por_aeroxerador_dia
    (aeroxerador_id,dia,data_hora,potencia_kw) VALUES
    (%s,%s,%s,%s)
    """,(l["aeroxerador_id"],dia,l["data_hora"],l["potencia_kw"]))

    # alarmas_por_dia

    if l["estado"] == "alarma":
        session.execute(
            """
            INSERT INTO alarmas_por_dia
            (dia, data_hora, aeroxerador_id, vento_ms, direccion_graos, potencia_kw, rotor_rpm, temp_xerador_c, estado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (dia, l["data_hora"], l["aeroxerador_id"], l["vento_ms"], l["direccion_graos"],
             l["potencia_kw"], l["rotor_rpm"], l["temp_xerador_c"], l["estado"])
        )

    # ultimas_lecturas_por_parque
    session.execute(
        """
        INSERT INTO ultimas_lecturas_por_parque
        (parque_id, aeroxerador_id, data_hora, vento_ms, direccion_graos, potencia_kw, rotor_rpm, temp_xerador_c, estado)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        ("Monte Brañas", l["aeroxerador_id"], l["data_hora"], l["vento_ms"], l["direccion_graos"],
         l["potencia_kw"], l["rotor_rpm"], l["temp_xerador_c"], l["estado"])
    )


print("Terminada la carga")
cluster.shutdown()