# MANUAL INCLINOMETER FILE
#
# IP_GPM-GCO_54_010_A	22/07/2019 14:15:00	-0.3	0
# IP_GPM-GCO_54_015_A	22/07/2019 14:15:00	-0.4	0
# IP_GPM-GCO_54_020_A	22/07/2019 14:15:00	-0.5	0
# IP_GPM-GCO_54_025_A	22/07/2019 14:15:00	-0.5	0
# IP_GPM-GCO_54_010_B	22/07/2019 14:15:00	-0.2	0
# IP_GPM-GCO_54_015_B	22/07/2019 14:15:00	-0.3	0
# IP_GPM-GCO_54_020_B	22/07/2019 14:15:00	-0.5	0
# IP_GPM-GCO_54_025_B	22/07/2019 14:15:00	-0.4	0

# __________________________________________________________

def add_sensor(output: model.Output, code: str, sensor_type: str, location: model.Location = None, parent: str = None):
    sensor = output.get_sensor(code)

    if not sensor:
        sensor = model.Sensor(
            code=code,
            name=code,
            type=sensor_type,
            location=location,
            parent=parent
        )
        output.add_sensor(sensor)

    return sensor


def create_chain(output, code: str, starting_chainage: float, segment_length: float):
    chain_sensor = add_sensor(output, code, model.SensorType.MANUAL_INCLINOMETERS)

    return chain_sensor


def create_segment(output: model.Output, parent_chain: model.Sensor, segment_code: str, axis: str, chainage: float,
                   timestamp: datetime, value: float, error: int):
    global add_sensor
    global value_rex

    chain_dm = chainage / 10
    location = model.Location(
        coordinates=model.Coordinates(
            type=model.LocationType.RELATIVE,
            lng=0,
            lat=0,
            alt=chain_dm,
            coordSystem=parent_chain.code),
        kilometerPoint=chain_dm,
        comment='')
    segment_sensor = add_sensor(output, segment_code, model.SensorType.CHAIN_SEGMENTS, location, parent_chain.code)
    segment_sensor.add_property(model.Property(
        code='model',
        value=parent_chain.code
    ))
    ad_code = f'{axis}_axis'
    segment_sensor.add_acquired_datapoint(
        model.AcquiredDatapoint(
            code=ad_code,
            name=ad_code,
            unit=model.Unit.LENGTH_MM,
            decimals=1,
            values=[
                model.DatapointValue(
                    timestamp=helper.parse_datetime(timestamp, "%d/%m/%Y %H:%M"),
                    value=value,
                    error=error,
                )
            ],
        )
    )


# __________________________________________________________

current_sensor = None
value_rex = re.compile('^((.+)_(\d{1,4})_(.+))\t([\d]{2}/[\d]{2}/[\d]{4} [\d]{2}:[\d]{2})\t([\-\d\.]+)\t(\d+)$')
value_rex_notime = re.compile('^((.+)_(\d{1,4})_(.+))\t([\d]{2}/[\d]{2}/[\d]{4})\t([\-\d\.]+)\t(\d+)$')

for l in helper.to_lines(file):

    if not l.strip():
        continue

    result = value_rex.search(l)

    if result is None:
        with_time = False
        result = value_rex_notime.search(l)
        if result is None:
            log.warn(f'Invalid line: {l}')
            output.warn(f'Invalid line: {l}')
            continue
    else:
        with_time = True

    if current_sensor is None:
        sensor = create_chain(output, code=result[2].replace("-", "_"), starting_chainage=0, segment_length=500)
        current_sensor = sensor
    else:
        sensor = current_sensor

    chainage = int(result[3])
    axis = result[4]
    segment_code = f'{sensor.code}_{chainage:0>3}'
    timestamp = result[5]
    if not with_time:
        timestamp = f'{timestamp} 00:00'

    value = result[6]
    error = int(result[7])
    # log.debug(f'create_segment(output, sensor, {segment_code}, {axis}, {chainage}, timestamp, value, error)')
    create_segment(output, sensor, segment_code, axis, chainage, timestamp, value, error)

