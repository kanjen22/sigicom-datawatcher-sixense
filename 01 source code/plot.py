from pytz import timezone
from API_helpers import *

# from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib
import matplotlib.dates as mdates

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt


def data_to_plot(sn, sntz, start_time, end_time):
    # start_time = timezone(sntz).localize(start_time).timestamp()
    # end_time = timezone(sntz).localize(end_time).timestamp()
    print("sigi start time: ", start_time)
    print("sigi end time: ", end_time)
    # (value, timestamp)
    interDic = {"L": [], "T": [], "V": [], "R": []}
    data_rows = get_data(sn, start_time, end_time, Type="intervals")
    for data in data_rows:
        val = data["value"] if "value" in data else data["max"]
        ts, vals = datetime.strptime(data["datetime"], "%Y-%m-%d %H:%M:%S"), val
        interDic[data["label"]].append((ts, float(vals)))

    return interDic


def plotting(sn, inD, start_time, end_time):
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
