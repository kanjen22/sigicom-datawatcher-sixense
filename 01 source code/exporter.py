import shutil
import pathlib as pt
from datetime import datetime

from api_client import get_battv
from utils import convert_datetime_timezone

# get logger
import logging
logger = logging.getLogger("datawatcher")

from config import SERVER_TZ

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
    """
    return exported file name if export successful, else raise error.
    The exported datafile will in ID_tz timezone

    SN: sensor serial number, str
    ID_tz: sensor timezone, str, e.g. "America/Los_Angeles"
    data: list of dict, with keys "datetime"(in ID_tz), "value"/"max", "label", and optionally "frequency"
    last_t_dict: dict of last data timestamp for each sensor in PST, {SN: datetime in PST}
    include_freq: whether to include frequency data in export, bool
    output_path: output path, str
    
    returns: (filename, has_interval_data)
        filename: str, exported filename
        has_interval_data: bool, True if interval data was written, False if battery data only
    
    """
    data_ln = []
    intervals_written = 0
    try:
        last_t_ID_tz = None
        if last_t_dict:
            # convert last_t from PST to ID_tz
            last_t_PST = last_t_dict[str(SN)].replace(tzinfo=None)
            last_t_ID_tz = convert_datetime_timezone(last_t_PST, "America/Los_Angeles", ID_tz)
        
        # interval data
        for item in data:
            if (
                not last_t_dict or
                datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S") > last_t_ID_tz.replace(tzinfo=None)
            ):
                intervals_written += 1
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
        
        # battery data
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

        # determine filename based on whether interval data was written
        if intervals_written > 0:
            # use last data point timestamp — meaningful, matches file content
            last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
            f_t = last_t_ID_tz.strftime("%Y-%m-%dT%H_%M_%S")
        else:
            # no new interval data — use current time in sensor timezone to avoid filename collision
            f_t = convert_datetime_timezone(datetime.now(), SERVER_TZ, ID_tz).strftime("%Y-%m-%dT%H_%M_%S")

        # # update last_t_ID_tz if we have new data, else use last_t_ID_tz from last_t_dict
        # if data:
        #     last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")    
        # f_t = last_t_ID_tz.strftime("%Y-%m-%dT%H_%M_%S")  # in ID_tz timezone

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
        print(f"Data exported for sensor {SN}: {output_path}\\{f_name} ({intervals_written} interval rows written)")
        
        return f_name, intervals_written > 0
    
    except FileNotFoundError as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: output path does not exist") from e
    except KeyError as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: unexpected data format, missing key {e}") from e
    except Exception as e:
        raise RuntimeError(f"export_data failed for sensor {SN}: {e}") from e
    