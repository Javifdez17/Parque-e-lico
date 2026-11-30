import argparse

from cassandra import ConsistencyLevel, Unavailable
from cassandra.cluster import Cluster
from cassandra.policies import FallthroughRetryPolicy
from cassandra.query import SimpleStatement


def main():
    niveles = {"QUORUM": ConsistencyLevel.QUORUM, "ALL": ConsistencyLevel.ALL}

    parser = argparse.ArgumentParser()
    parser.add_argument("aeroxerador_id", help="Por ejemplo, MB-01")
    parser.add_argument("dia", help="Fecha con formato AAAA-MM-DD")
    parser.add_argument("nivel", choices=niveles)
    args = parser.parse_args()

    consulta = SimpleStatement(
        "SELECT data_hora, potencia_kw FROM app.lecturas_por_aeroxerador_dia "
        "WHERE aeroxerador_id = %s AND dia = %s LIMIT 1",
        consistency_level=niveles[args.nivel],
        retry_policy=FallthroughRetryPolicy(),
    )

    print(f"Lectura de {args.aeroxerador_id}, día {args.dia}, con {args.nivel}")
    cluster = Cluster(["cassandra1"])
    try:
        session = cluster.connect()
        fila = session.execute(consulta, (args.aeroxerador_id, args.dia)).one()
    except Unavailable as error:
        print("Resultado: Unavailable")
        print(f"Réplicas necesarias: {error.required_replicas}")
        print(f"Réplicas disponibles: {error.alive_replicas}")
        return 1
    finally:
        cluster.shutdown()

    if fila is None:
        print("La consulta respondió, pero no hay lecturas para ese día.")
        return 2

    print(f"Resultado: lectura encontrada a las {fila.data_hora}")
    print(f"Potencia: {fila.potencia_kw} kW")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())