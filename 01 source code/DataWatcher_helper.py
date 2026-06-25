from datetime import datetime, timedelta
import socket
from api_client import upload_url, get_data
from exporter import export_data
from utils import convert_datetime_timezone, translate_data

# get logger
import logging
logger = logging.getLogger("datawatcher")

import select
from config import SIGICOM_IP, SERVER_TZ

# Sigicom API requires search window to be at least 1 hour.
# We use 1.5 hours as a buffer to avoid edge cases.
MIN_SEARCH_WINDOW_SECONDS = 4500  # 1.25 hours

def dataWatcher(config, sensors_data: dict) -> None:
    # unpack config
    external_IP = config.ip_address
    port_No = config.port_no
    output_path = config.output_path
    sensor_IDs = config.sensor_IDs
    include_freq = config.include_freq

    # log start of dataWatcher
    logger.info("\n#### Automatic data downloading function start ####")

    # register webhook URL with API
    try:
        upload_url(external_IP, port_No, sensor_IDs)
    except Exception as e:
        logger.error(f"Failed to upload webhook URL: {e}", exc_info=True)
        print("Failed to register webhook URL. Check your IP and port settings.")
        return  # no point continuing if we can't register
    
    # set up socket
    HOST = ""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind((HOST, int(port_No)))
    except OSError as e:
        logger.error(f"Failed to bind socket on port {port_No}: {e}", exc_info=True)
        print(f"Failed to bind socket on port {port_No}. Is the port already in use?")
        raise RuntimeError(f"Failed to bind socket on port {port_No}. Is the port already in use?") from e
    s.listen()

    # initialize last_t_dict — 2 hours ago in PST as starting point
    now = convert_datetime_timezone(datetime.now(), SERVER_TZ, "America/Los_Angeles")
    last_hourly_trigger = None
    last_t = now - timedelta(seconds=7200)
    last_t_dict = {sensor_ID: last_t for sensor_ID in sensor_IDs}

    print("DataWatcher running. Press Ctrl+C to stop and return to main menu.")

    try:
        while True:
            # select() waits up to 1 second, but acts immediately if connection is made
            readable, _, _ = select.select([s], [], [], 1)

            et_PST = convert_datetime_timezone(
                datetime.now(), SERVER_TZ, "America/Los_Angeles"
            )
            ################################
            #### On-hour manual trigger ####
            ################################
            current_hour = et_PST.replace(minute=0, second=0, microsecond=0)
            if et_PST.minute == 10 and last_hourly_trigger != current_hour:
                last_hourly_trigger = current_hour
                for SN in sensor_IDs:
                    try:
                        ID_tz = sensors_data[SN].zone
                        # ensure search window >= 1.25 hrs to meet Sigicom API minimum requirement of 1 hr
                        st_PST = min(last_t_dict[SN], et_PST - timedelta(seconds=MIN_SEARCH_WINDOW_SECONDS))
                        st_ID_tz = convert_datetime_timezone(st_PST, "America/Los_Angeles", ID_tz)
                        et_ID_tz = convert_datetime_timezone(et_PST, "America/Los_Angeles", ID_tz)
                        log_msg = (
                            f"\n#### On-hour manual trigger ####\n"
                            f"Hourly trigger — sensor: {str(SN)}\n"
                            f"Search start: {st_ID_tz.strftime("%Y-%m-%d %H:%M:%S")} ({ID_tz})\n"
                            f"Search end: {et_ID_tz.strftime("%Y-%m-%d %H:%M:%S")} ({ID_tz})"
                        )
                        # get sensor timezone
                        if et_PST - last_t_dict[SN] <= timedelta(minutes=10):
                            log_msg += "\n >>> skipped, data already received in past 10 minutes"
                            print(log_msg)
                            logger.info(log_msg)
                            continue

                        data = get_data(SN, ID_tz, st_ID_tz, et_ID_tz, aggregator=False)  # data in ID_tz timezone
                        filename, has_interval_data = export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path)

                        if has_interval_data:
                            # convert last_t back to PST
                            last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
                            # update last_t_dict in PST
                            last_t_dict[SN] = convert_datetime_timezone(last_t_ID_tz, ID_tz, "America/Los_Angeles")
                            log_msg += f"\n >>> exported successfully with data to {output_path}/{filename}"
                        else:
                            log_msg += f"\n >>> exported with battery data only to {output_path}/{filename}"
                        print(log_msg)
                        logger.info(log_msg)
                    except Exception as e:
                        # one sensor failed — log it and move to next sensor
                        logger.error(f"Hourly trigger failed for sensor {SN}: {e}", exc_info=True)
                        print(f"Error processing sensor {SN} — see log for details")

            ################################
            ### In-hour automatic trigger ##
            ################################
            if readable:
                try:
                    conn, addr = s.accept()
                    # TODO: replace hardcoded IP with config.allowed_ips when implemented in v2.3.1
                    if addr[0] != SIGICOM_IP:
                        # print(f"Ignored connection from unexpected IP: {addr[0]}")
                        conn.close()    # close connection to avoid resource leak
                        continue

                    with conn:  # only needs to open for recv
                        msg = conn.recv(1024)

                    data_dict = translate_data(msg)
                    if data_dict is None:
                        raise ValueError("translate_data returned None — message was not valid")
                    
                    if list(data_dict["data"]["data_types"].keys())[0] != "interval":
                        continue  # skip if not interval data silently

                    SN = str(data_dict["data"]["serial"])
                    if SN not in sensor_IDs:
                        print(f"Ignored message from sensor {SN} — not in sensor list")
                        continue

                    ID_tz = sensors_data[SN].zone
                    # ensure search window >= 1.25 hrs to meet Sigicom API minimum requirement of 1 hr
                    st_PST = min(last_t_dict[SN], et_PST - timedelta(seconds=MIN_SEARCH_WINDOW_SECONDS))
                    st_ID_tz = convert_datetime_timezone(st_PST, "America/Los_Angeles", ID_tz)
                    # Add 2-min buffer: the webhook fires the instant the threshold is detected,
                    # potentially before the interval record is indexed by the API. The buffer also
                    # prevents the minute-precision truncation in generate_search_url from dropping
                    # the threshold record when et_PST is at the same minute as the event.
                    et_ID_tz = convert_datetime_timezone(et_PST + timedelta(minutes=2), "America/Los_Angeles", ID_tz)
                    log_msg = (
                        f"\n#### In-hour automatic trigger ####\n"
                        f"Trigger json: {data_dict}\n"
                        f"Sensor: {str(SN)}\n"
                        f"Search start: {st_ID_tz.strftime("%Y-%m-%d %H:%M:%S")} ({ID_tz}).\n"
                        f"Search end: {et_ID_tz.strftime("%Y-%m-%d %H:%M:%S")} ({ID_tz})"
                    )
                    data = get_data(SN, ID_tz, st_ID_tz, et_ID_tz, aggregator=False)  # data in ID_tz timezone
                    filename, has_interval_data = export_data(SN, ID_tz, data, last_t_dict, include_freq, output_path)
                    
                    if has_interval_data:
                        # convert last_t back to PST
                        last_t_ID_tz = datetime.strptime(data[-1]["datetime"], "%Y-%m-%d %H:%M:%S")
                        # update last_t_dict in PST
                        last_t_dict[SN] = convert_datetime_timezone(last_t_ID_tz, ID_tz, "America/Los_Angeles")
                        log_msg += f"\n >>> exported successfully with data to {output_path}/{filename}"
                    else:
                        log_msg += f"\n >>> exported with battery data only to {output_path}/{filename}"

                    print(log_msg)
                    logger.info(log_msg)
                        
                except Exception as e:
                    # one connection failed — log it and keep the loop alive
                    logger.error(f"Error handling incoming connection: {e}", exc_info=True)
                    print("Error handling connection — see log for details")

    except KeyboardInterrupt:
        print("\nAutomatic data downloading stopped. Returning to main menu...")
    finally:
        s.close()
        logger.info("\n#### Automatic data downloading function stopped. Socket closed cleanly. ####")
