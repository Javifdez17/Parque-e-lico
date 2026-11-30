import argparse
import csv
import sys
from datetime import date, datetime, time, timedelta, timezone
from random import Random
from typing import Iterator

MINUTOS_ENTRE_LECTURAS = 10
LECTURAS_POR_DIA = 24 * 60 // MINUTOS_ENTRE_LECTURAS
AEROXERADORES = tuple(f"MB-{numero:02d}" for numero in range(1, 13))


def horarios_do_dia(dia: date) -> Iterator[datetime]:
    """Xera as 144 horas de lectura do día, de 00:00 a 23:50 en UTC."""
    inicio = datetime.combine(dia, time.min, tzinfo=timezone.utc)
    paso = timedelta(minutes=MINUTOS_ENTRE_LECTURAS)

    for intervalo in range(LECTURAS_POR_DIA):
        yield inicio + intervalo * paso


def quendas_do_dia(dia: date) -> Iterator[tuple[str, datetime]]:
    """Asocia cada horario cos 12 aeroxeradores."""
    for data_hora in horarios_do_dia(dia):
        for aeroxerador_id in AEROXERADORES:
            yield aeroxerador_id, data_hora


def potencia_do_vento(vento_ms: float) -> float:
    if vento_ms < 3.0 or vento_ms > 25.0:
        return 0.0

    if vento_ms >= 12.0:
        return 3000.0

    # Entre 3 e 12 m/s, a potencia medra de forma lineal ata 3.000 kW.
    return round(3000.0 * (vento_ms - 3.0) / (12.0 - 3.0), 1)


def vento_e_potencia(azar: Random) -> tuple[float, float]:
    # Calculamos a potencia a partir do vento que se garda na lectura.
    vento_ms = round(azar.uniform(0.0, 30.0), 1)
    return vento_ms, potencia_do_vento(vento_ms)


def xera_lecturas(
    data_inicio: date, dias: int, semente: int
) -> Iterator[dict[str, str | datetime | int | float]]:
    """Xera lecturas reproducibles en UTC desde a data inicial incluída.

    O cargador pode usar dias=1 para a proba de recuperación do nodo.
    """
    if dias < 1:
        raise ValueError("O número de días debe ser polo menos 1")

    azar = Random(semente)

    for desprazamento in range(dias):
        dia = data_inicio + timedelta(days=desprazamento)

        for aeroxerador_id, data_hora in quendas_do_dia(dia):
            vento_ms, potencia_kw = vento_e_potencia(azar)
            direccion_graos = azar.randrange(360)
            temp_xerador_c = round(azar.uniform(10.0, 80.0), 1)

            if potencia_kw == 0.0:
                estado = "parado"
                rotor_rpm = 0.0
            else:
                rotor_rpm = round(min(16.0, 16.0 * vento_ms / 12.0), 1)
                estado = "ok"

                # O 1,4 % das lecturas en marcha dá arredor do 1 % do total.
                if azar.random() < 0.014:
                    estado = "alarma"
                    temp_xerador_c = round(azar.uniform(81.0, 90.0), 1)

            yield {
                "aeroxerador_id": aeroxerador_id,
                "data_hora": data_hora,
                "vento_ms": vento_ms,
                "direccion_graos": direccion_graos,
                "potencia_kw": potencia_kw,
                "rotor_rpm": rotor_rpm,
                "temp_xerador_c": temp_xerador_c,
                "estado": estado,
            }
            

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Xera lecturas dos aeroxeradores en formato CSV."
    )
    parser.add_argument(
        "--inicio",
        type=date.fromisoformat,
        required=True,
        help="Data inicial en formato AAAA-MM-DD.",
    )
    parser.add_argument("--dias", type=int, default=7)
    parser.add_argument("--semente", type=int, required=True)
    args = parser.parse_args()

    if args.dias < 7:
        parser.error("--dias debe ser polo menos 7")

    lecturas = xera_lecturas(args.inicio, args.dias, args.semente)
    primeira = next(lecturas)

    escritor = csv.DictWriter(sys.stdout, fieldnames=list(primeira))
    escritor.writeheader()
    escritor.writerow(primeira)
    escritor.writerows(lecturas)


if __name__ == "__main__":
    main()