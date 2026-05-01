import shutil
import pathlib as pt
from datetime import datetime

from api_client import get_battv
from utils import convert_datetime_timezone

# get logger
import logging
logger = logging.getLogger("datawatcher")

def move_file(src_folder, dst_folder, file_name):
    src_path = f"{src_folder}/{file_name}"
    dst_path = f"{dst_folder}/{file_name}"
    try:
        shutil.move(src_path, dst_path)
    except FileNotFoundError as e:
        raise RuntimeError(f"move_file: file '{file_name}' not found in {src_folder}") from e
    except Exception as e:
        raise RuntimeError(f"move_file: unexpected error moving '{file_name}': {e}") from e
    

def export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path) -> bool:
    data_ln = []
    try:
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
                    + "_inter_"
                    + item["label"]
                    + "\t"
                    + datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S").strftime(
                        "%d/%m/%Y %H:%M:%S"
                    )
                    + "\t" + val + "\t0\n"
                )
                # frequency data
                if include_freq and "frequency" in item and item["frequency"] is not None:
                    data_ln.append(
                        str(item["SN"])
                        + "_inter_freq_"
                        + item["label"]
                        + "\t"
                        + datetime.strptime(
                            item["datetime"], "%Y-%m-%d %H:%M:%S"
                        ).strftime("%d/%m/%Y %H:%M:%S")
                        + "\t"
                        + item["frequency"]
                        + "\t0\n"
                    )
        batt_v_time, batt_v, batt_l_time, batt_level = get_battv(SN)
        batt_v_time = convert_datetime_timezone(batt_v_time, "UTC", ID_tz)
        batt_l_time = convert_datetime_timezone(batt_l_time, "UTC", ID_tz)
        data_ln.append(
            str(SN) + "_bat_V\t"
            + batt_v_time.strftime("%d/%m/%Y %H:%M:%S")
            + "\t" + str(batt_v) + "\t0\n"
        )
        data_ln.append(
            str(SN) + "_bat_level\t"
            + batt_l_time.strftime("%d/%m/%Y %H:%M:%S")
            + "\t" + str(batt_level) + "\t0\n"
        )

        last_data_time = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
        f_t = last_data_time.strftime("%Y-%m-%dT%H_%M_%S")  # sensor timezone, meaningful
        f_name = f"{SN}_{f_t}.txt"
        output_path_tmp = output_path + "\\tmp\\"

        # Write to tmp folder first, then move atomically to output folder.
        # This prevents the scheduled batch task from reading incomplete files
        # if it fires while a write is in progress.
        pt.Path(output_path_tmp).mkdir(parents=True, exist_ok=True)  # create tmp folder if not exist
        with open(output_path_tmp + f_name, "w") as f:
            f.writelines(data_ln)
        move_file(output_path_tmp, output_path, f_name)  # move file from tmp folder to export folder
        shutil.rmtree(output_path_tmp) # delete tmp folder after file move
        print(f"Data exported for sensor {SN}: {output_path}\\{f_name}")
    except FileNotFoundError as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: output path does not exist") from e
    except KeyError as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: unexpected data format, missing key {e}") from e
    except Exception as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: {e}") from e