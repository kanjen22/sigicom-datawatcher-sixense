import pandas as pd
import pytz
import requests
import json
import time
from datetime import datetime
import re
import pathlib as pt
import matplotlib.pyplot as plt
import shutil

# ---------- log in credential ------------
user = "user"
token = "7569:54e8b0f9c2156fcd9e764e4511d7e267df79c37f76e26b06a643eed324f7864b"
header = {"Accept": "application/json", "Content-Type": "application/json"}


def convert_datetime_timezone(dt, tz1, tz2):
    tz1 = pytz.timezone(tz1)
    tz2 = pytz.timezone(tz2)
    dt = tz1.localize(dt)
    dt = dt.astimezone(tz2)
    return dt


def trans_data(data):
    try:
        data = data.decode("utf-8")
        data = re.findall(r'{\\"rule\S+}}', data)[0]
        data = re.sub("\\\\", "", data)
        data = json.loads(data)
        return data
    except Exception as e:
        print(e)
        print("This is not a valid data message.\n")


def generate_search_url(SN, start_time, end_time):
    """
    Return search_url with SN, start_time, and end_time

    SN: serial number, str
    start_time: datetime object
    end_time: datetime object
    """
    data = {
        "datetime_from": start_time.strftime("%Y-%m-%d %H:%M"),
        "datetime_to": end_time.strftime("%Y-%m-%d %H:%M"),
    }
    # convert all keys values to string type
    data = json.dumps(data, default=str)
    response = requests.post(
        "https://soldataus.infralogin.com/api/v1/sensor/{}/search".format(SN),
        data=data,
        headers=header,
        auth=("user", token),
    )
    if response.status_code == 200:
        search_url = response.json()["self_url"]
    else:
        print("Error from API no data or invalid time period")
        search_url = False
    return search_url


def check_search_state(search_url):
    response = requests.get(
        "https://soldataus.infralogin.com" + search_url,
        headers=header,
        auth=("user", token),
    )
    state = response.json()["state"]
    return state


def search_data(search_url):
    res = requests.get(
        f"https://soldataus.infralogin.com{search_url}/data",
        headers=header,
        auth=("user", token),
    )
    data = res.json()
    return data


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


def get_data(SN, ID_tz, sdt, edt, Type="intervals"):
    """
    return requested data of the given time frame

    SN: serial number, str
    sdt: start datetime, datetime object
    edt: end datetime, datetime object
    Type: data type, str
    """
    search_url = generate_search_url(SN, sdt, edt)

    if search_url:
        for _ in range(100):
            state = check_search_state(search_url)
            print(state)
            # break loop if finished or aborted
            if state in ["finished", "abort"]:
                break
            time.sleep(3)

        value = search_data(search_url)
        data = json_to_list(value, Type)
        # convert ts from PST to ID_tz
        for i, item in enumerate(data):
            item["datetime"] = convert_datetime_timezone(
                datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S"),
                "America/Los_Angeles",
                ID_tz,
            ).strftime("%Y-%m-%d %H:%M:%S")
            data[i]["datetime"] = item["datetime"]
    else:
        data = False
        
    return data


def get_battv(SN):
    res = requests.get(
        "https://soldataus.infralogin.com/api/v1/logger/116586",
        headers=header,
        auth=("user", token),
    )
    res = requests.get(
        "https://soldataus.infralogin.com/api/v1/logger",
        headers=header,
        auth=("user", token),
    )
    data = res.json()
    for sensor in data:
        serial = str(sensor["serial"])
        if serial == SN:
            if not len(sensor["battery_voltage"]):
                print("Error from API no battery data")
                return False
            else:
                batt_time_1, batt_v_1 = list(sensor["battery_voltage"][0].items())[-1]
                if len(sensor["battery_voltage"]) == 2:
                    batt_time_2, batt_v_2 = list(sensor["battery_voltage"][1].items())[
                        -1
                    ]
                    if int(batt_time_1) >= int(batt_time_2):
                        batt_v_time = int(batt_time_1)
                        batt_v = round(batt_v_1, 2)
                    else:
                        batt_v_time = int(batt_time_2)
                        batt_v = round(batt_v_2, 2)
                else:
                    batt_v_time, batt_v = int(batt_time_1), round(batt_v_1, 2)
            batt_v_time = datetime.fromtimestamp(batt_v_time).strftime(
                "%d/%m/%Y %H:%M:%S"
            )

            batt_l_time, batt_level = list(sensor["battery_level"][0].items())[-1]
            batt_l_time = datetime.fromtimestamp(int(batt_l_time)).strftime(
                "%d/%m/%Y %H:%M:%S"
            )
    return batt_v_time, batt_v, batt_l_time, batt_level


def export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path) -> bool:
    try:
        data_ln = []
        for item in data:
            if last_t_dict:
                # convert last_t from PST to ID_tz
                last_t = last_t_dict[str(SN)].replace(tzinfo=None)
                last_t = convert_datetime_timezone(last_t, "America/Los_Angeles", ID_tz)
            if not last_t_dict or datetime.strptime(
                item["datetime"], "%Y-%m-%d %H:%M:%S"
            ) > last_t.replace(tzinfo=None):
                val = item["value"] if "value" in item else item["max"]
                # V, L, T, R data
                data_ln.append(
                    str(item["SN"])
                    + "_"
                    + "inter"
                    + "_"
                    + item["label"]
                    + "\t"
                    + datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S").strftime(
                        "%d/%m/%Y %H:%M:%S"
                    )
                    + "\t"
                    + val
                    + "\t"
                    + "0\n"
                )
                # frequency data
                if (
                    include_freq
                    and "frequency" in item
                    and item["frequency"] is not None
                ):
                    data_ln.append(
                        str(item["SN"])
                        + "_"
                        + "inter"
                        + "_"
                        + "freq"
                        + "_"
                        + item["label"]
                        + "\t"
                        + datetime.strptime(
                            item["datetime"], "%Y-%m-%d %H:%M:%S"
                        ).strftime("%d/%m/%Y %H:%M:%S")
                        + "\t"
                        + item["frequency"]
                        + "\t"
                        + "0\n"
                    )
        batt_v_time, batt_v, batt_l_time, batt_level = get_battv(SN)
        batt_v_time = convert_datetime_timezone(datetime.strptime(batt_v_time, "%d/%m/%Y %H:%M:%S"), "America/Los_Angeles", ID_tz)
        batt_l_time = convert_datetime_timezone(datetime.strptime(batt_l_time, "%d/%m/%Y %H:%M:%S"), "America/Los_Angeles", ID_tz)
        data_ln.append(
            str(SN)
            + "_"
            + "bat_V"
            + "\t"
            + batt_v_time.strftime("%d/%m/%Y %H:%M:%S")
            + "\t"
            + str(batt_v)
            + "\t"
            + "0\n"
        )
        data_ln.append(
            str(SN)
            + "_"
            + "bat_level"
            + "\t"
            + batt_l_time.strftime("%d/%m/%Y %H:%M:%S")
            + "\t"
            + str(batt_level)
            + "\t"
            + "0\n"
        )

        f_t = datetime.now().strftime("%Y-%m-%dT%H_%M_%S")
        f_name = f"{SN}_{f_t}.txt"
        f_folder = f"{output_path}\\"  # {SN}\\"
        f_path = f_folder + "tmp\\" + f_name
        # create tmp folder if not exist
        pt.Path(f_folder + "tmp\\").mkdir(parents=True, exist_ok=True)
        # write txt file
        with open(f_path, "w") as f:
            f.writelines(data_ln)
        f.close()
        # move file from tmp folder to export folder
        moveFile(f_folder + "tmp\\", f_folder, f_name)
        # delete tmp folder after file move
        shutil.rmtree(f_folder + "tmp")
        # successful file export
        print(f"data is exported to:", f_path)
        return True
    except Exception as e:
        print("error in export_data", e)
        return False


def moveFile(src_folder, dst_folder, file_name):
    src_path = f"{src_folder}/{file_name}"
    dst_path = f"{dst_folder}/{file_name}"
    try:
        shutil.move(src_path, dst_path)  # Move the file
        print(
            f"File '{file_name}' moved successfully from {src_folder} to {dst_folder}"
        )
    except FileNotFoundError:
        print(f"File '{file_name}' not found in {src_folder}")
    except Exception as e:
        print(f"Error: {e}")


def listProjects(data) -> None:
    # print all available projects for user
    project_df = pd.DataFrame(
        {
            "ProjectName": [data[i].name for i in data.keys()],
            "ProjectID": list(data.keys()),
        }
    )
    # project_df = project_df.sort_values(by=['ProjectName'])
    # project_df.insert(0, 'ProjectNo.', np.linspace(1, len(project_df), len(project_df)).astype(int), True)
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
    # project_df = project_df.sort_values(by=['ProjectName'])
    # project_df.insert(0, 'ProjectNo.', np.linspace(1, len(project_df), len(project_df)).astype(int), True)
    print(f"\n========= Sensor list ===========")
    print(sensor_df.to_string(columns=["SensorName", "SensorID"], index=False))


def plotting(sn, ID_tz, start_time, end_time):

    # start_time = timezone(sntz).localize(start_time).timestamp()
    # end_time = timezone(sntz).localize(end_time).timestamp()
    print("sigi start time: ", start_time)
    print("sigi end time: ", end_time)
    # (value, timestamp)
    inD = {"L": [], "T": [], "V": [], "R": []}
    data_rows = get_data(sn, ID_tz, start_time, end_time, Type="intervals")
    for data in data_rows:
        val = data["value"] if "value" in data else data["max"]
        ts, vals = datetime.strptime(data["datetime"], "%Y-%m-%d %H:%M:%S"), val
        ts = convert_datetime_timezone(ts, ID_tz, ID_tz)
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
    if len(inD["L"]) > 0:
        (inter_val_R,) = ax1.plot(
            *zip(*inD["R"]), color="teal", label="intervals_R", alpha=0.7
        )
        (inter_val_L,) = ax1.plot(
            *zip(*inD["L"]), color="purple", label="intervals_L", alpha=0.7
        )
        (inter_val_T,) = ax1.plot(
            *zip(*inD["T"]), color="red", label="intervals_T", alpha=0.7
        )
        (inter_val_V,) = ax1.plot(
            *zip(*inD["V"]), color="blue", label="intervals_V", alpha=0.7
        )
    lines = ax1.get_lines()
    lines.extend(ax1.collections)
    for lin in lines:
        lineDict[lin.get_label()] = lin

    # convert start_time and end_time
    start_time = start_time.replace(tzinfo=None)
    end_time = end_time.replace(tzinfo=None)
    start_time = convert_datetime_timezone(start_time, "America/Los_Angeles", ID_tz)
    end_time = convert_datetime_timezone(end_time, "America/Los_Angeles", ID_tz)
    ax1.set_xlim([start_time, end_time])
    # ax1.set_xlim([start_time.replace(tzinfo=None), end_time.replace(tzinfo=None)])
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

    return data_rows
