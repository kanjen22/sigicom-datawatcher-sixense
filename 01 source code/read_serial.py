from models import WatcherConfig


def read_serial(file_path):
    ip_address, port_no, sensor_IDs = None, None, []
    try:
        # Open the file for reading
        with open(file_path, "r") as f:
            # Loop through each line in the file
            for line in f:
                line = line.replace("\n", "")
                if not line or line[0] == "#":
                    continue
                # IP Address
                if "IP Address" in line:
                    ip_address = line.split(":")[1].strip()
                elif "Port Number" in line:
                    port_no = line.split(":")[1].strip()
                elif "Output Path" in line:
                    output_path = line.split(":", 1)[1].strip() if ":" in line else None
                elif "Server Timezone" in line:
                    server_tz = line.split(":")[1].strip()
                elif "Include Frequency" in line:
                    include_freq = True if line.split(":")[1].strip() == "1" else False
                else:
                    sensor_IDs.append(line)
    except Exception as e:
        raise Exception("failed to read serial.txt, error message: " + str(e))
    
    return WatcherConfig(ip_address, port_no, output_path, sensor_IDs, server_tz, include_freq)
