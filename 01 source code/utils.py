import re
import json
import pandas as pd
import pytz
import matplotlib.pyplot as plt
from datetime import datetime


def json_to_list(js, key):
    rows = []
    SN = js["meta"]["devices"][0]["serial"]
    for data in js[key]:
        data_row = data[str(SN)][key]
        time = data["datetime"]
        for row in data_row:
            row["datetime"] = time
            row["SN"] = SN
            rows.append(row)
    return rows


def convert_datetime_timezone(dt, tz1, tz2):
    """
    return datetime object in target timezone
    dt: datetime object, timezone naive (no tzinfo)
    tz1: original timezone, str, e.g. "UTC
    tz2: target timezone, str, e.g. "America/Los_Angeles
    """
    tz1 = pytz.timezone(tz1)
    tz2 = pytz.timezone(tz2)
    # drop timezone aware
    dt = dt.replace(tzinfo=None)
    dt = tz1.localize(dt)
    dt = dt.astimezone(tz2)
    return dt


def translate_data(data):
    try:
        data = data.decode("utf-8")
        data = re.findall(r'{\\"rule\S+}}', data)[0]
        data = re.sub("\\\\", "", data)
        data = json.loads(data)
        return data
    except Exception as e:
        raise Exception(f"translate_data: This is not a valid data message. {e}") from e


def listProjects(data) -> None:
    # print all available projects for user
    project_df = pd.DataFrame(
        {
            "ProjectName": [data[i].name for i in data.keys()],
            "ProjectID": list(data.keys()),
        }
    )
    print("\n========= Project List ===========")
    print(project_df.to_string(columns=["ProjectName", "ProjectID"], index=False))


def listSensors(sensors_dic) -> None:
    # print all available projects for user
    sensor_df = pd.DataFrame(
        {
            "SensorName": [sensors_dic[i].name for i in sensors_dic.keys()],
            "SensorID": list(sensors_dic.keys()),
        }
    )
    print(f"\n========= Sensor list ===========")
    print(sensor_df.to_string(columns=["SensorName", "SensorID"], index=False))


def plotting(sn, data_rows, start_time, end_time):
    print("sigi start time: ", start_time)
    print("sigi end time: ", end_time)

    # re-organize to (value, timestamp) format for plotting, and convert to ID timezone
    inD = {"L": [], "T": [], "V": [], "R": []}
    for data in data_rows:
        val = data["value"] if "value" in data else data["max"]
        ts, vals = datetime.strptime(data["datetime"], "%Y-%m-%d %H:%M:%S"), val
        inD[data["label"]].append((ts, float(vals)))

    # set up plot and canvas
    """
    MplFigure.figure = figure
    MplFigure.canvas = canvas
    """
    # figure = plt.figure(facecolor=(0.195, 0.195, 0.195))
    figure = plt.figure(f"Vibration Data, Sensor SN: {sn}")
    figure.suptitle(f"Vibration Data, Sensor SN: {sn}")
    # canvas = FigureCanvas(figure)
    ax1 = figure.add_subplot(1, 1, 1)
    figure.subplots_adjust(bottom=0.2, top=1)
    # ax1.set_facecolor((0.2, 0.2, 0.2))
    # canvas.draw()

    ax1.clear()
    lineDict = {}
    for dir, color in zip(["R", "L", "T", "V"], ["teal", "purple", "red", "blue"]):
        if len(inD[dir]) > 0:
            (inter_val,) = ax1.plot(
                *zip(*inD[dir]), color=color, label=f"intervals_{dir}", alpha=0.7
            )
    lines = ax1.get_lines()
    lines.extend(ax1.collections)
    for lin in lines:
        lineDict[lin.get_label()] = lin

    ax1.set_xlim([start_time.replace(tzinfo=None), end_time.replace(tzinfo=None)])
    bottom, top = ax1.get_ylim()
    if top < 0.2:
        ax1.set_ylim(top=0.2)
    try:
        ax1.legend(prop={"size": 8})
    except:
        pass
    ax1.set_xlabel("time")
    ax1.set_ylabel("vibration (in/s)")
    ax1.grid(linestyle="--")
    for x in ax1.get_xticklabels():
        x.set_rotation(15)
    figure.tight_layout()
    # canvas.draw()
    plt.show()
