CREATE TABLE IF NOT EXISTS lecturas_por_aeroxerador_dia (
    aeroxerador_id text,
    dia date,
    data_hora timestamp,
    vento_ms decimal,
    direccion_graos int,
    potencia_kw decimal,
    rotor_rpm decimal,
    temp_xerador_c decimal,
    estado text,
    PRIMARY KEY ((aeroxerador_id, dia), data_hora)
) WITH CLUSTERING ORDER BY (data_hora DESC);

CREATE TABLE IF NOT EXISTS potencia_por_aeroxerador_dia (
    aeroxerador_id text,
    dia date,
    data_hora timestamp,
    potencia_kw decimal,
    PRIMARY KEY ((aeroxerador_id, dia), data_hora)
);
CREATE TABLE IF NOT EXISTS alarmas_por_dia (
    dia date,
    data_hora timestamp,
    aeroxerador_id text,
    vento_ms decimal,
    direccion_graos int,
    potencia_kw decimal,
    rotor_rpm decimal,
    temp_xerador_c decimal,
    estado text,
    PRIMARY KEY (dia, data_hora, aeroxerador_id)
) WITH CLUSTERING ORDER BY (data_hora ASC, aeroxerador_id ASC);

CREATE TABLE IF NOT EXISTS ultimas_lecturas_por_parque (
    parque_id text,
    aeroxerador_id text,
    data_hora timestamp,
    vento_ms decimal,
    direccion_graos int,
    potencia_kw decimal,
    rotor_rpm decimal,
    temp_xerador_c decimal,
    estado text,
    PRIMARY KEY (parque_id, aeroxerador_id)
);
