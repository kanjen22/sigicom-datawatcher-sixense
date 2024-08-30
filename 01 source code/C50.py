from API_helpers import *
from plot import *

ID = "116586"
start_time = datetime.strptime("2024-05-02 12:11", "%Y-%m-%d %H:%M")
end_time = datetime.strptime("2024-05-02 20:00", "%Y-%m-%d %H:%M")

try:
    # if is on east coats -> has to minus 3 hours then search
    ID_tz = "America/Los_Angeles"
    start_time = convert_datetime_timezone(start_time, ID_tz, "America/Los_Angeles")
    end_time = convert_datetime_timezone(end_time, ID_tz, "America/Los_Angeles")
    inD = data_to_plot(ID, ID_tz, start_time, end_time)
    get_battv(ID)
    # plotting(ID, inD, start_time, end_time)

except Exception as e:
    print(e)
