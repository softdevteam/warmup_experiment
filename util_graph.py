import math
import matplotlib
import matplotlib.style
matplotlib.style.use("ggplot")

# Display names that can't be formatted with .title()
BENCHMARKS = {
    "binarytrees":      "Binary Trees",
    "spectralnorm":     "Spectral Norm",
    "fannkuch_redux":   "Fannkuch Redux",
    "nbody":            "N-Body",
}

GRID_MINOR_X_DIVS = 20
GRID_MAJOR_X_DIVS = 10

GRID_MINOR_Y_DIVS = 12
GRID_MAJOR_Y_DIVS = 6

TICK_FONTSIZE = 12
SPINE_LINESTYLE = "solid"
SPINE_LINEWIDTH = 1
LINE_COLOUR = "#000000"
LINE_WIDTH = 1
TITLE_FONT_SIZE = 17
AXIS_FONTSIZE = 14
BASE_FONTSIZE = 13
FONT = {
    'family': 'sans',
    'weight': 'regular',
    'size': BASE_FONTSIZE,
}
matplotlib.rc('font', **FONT)


def style_axis(ax, major_xticks, minor_xticks, major_yticks, minor_yticks):
    ax.set_xticks(major_xticks)
    ax.set_xticks(minor_xticks, minor=True)
    ax.set_yticks(major_yticks)
    ax.set_yticks(minor_yticks, minor=True)

    x_ax = ax.get_xaxis()
    y_ax = ax.get_yaxis()

    x_ax.set_ticks_position('none')
    y_ax.set_ticks_position('none')
    x_ax.set_tick_params(labelsize=TICK_FONTSIZE)
    y_ax.set_tick_params(labelsize=TICK_FONTSIZE)

    ax.grid(which='minor', alpha=0.4)
    ax.grid(which='major', alpha=0.8)

    for i in ["top", "bottom"]:
        ax.spines[i].set_linestyle(SPINE_LINESTYLE)
        ax.spines[i].set_linewidth(SPINE_LINEWIDTH)

    for i in ["right", "left"]:
        ax.spines[i].set_visible(False)

    ax.frameon = False


def compute_grid_offsets(d_min, d_max, num):
    rng = float(d_max) - d_min
    freq =  rng / num
    return [d_min + i * freq for i in xrange(num + 1)]


def calculate_percentile(percentile, value, data):
    """Data should be a 1xn matrix.
    Use the nearest rank method.
    calculate_percentile : (float, float, float sequence) -> float
    """
    data_sorted = sorted(data)
    # Ordinal rank.
    rank = math.ceil((percentile / 100.0) * len(data_sorted))
    # Percentile value.
    value = data_sorted[int(rank) - 1]
    return value


def _clamp_window_size(index, data_size, window_size=200):
    """Return the window of data which should be used to calculate a moving
    window percentile or average. Clamped to the 0th and (len-1)th indices
    of the sequence.

    E.g.
    _clamp_window_size(50, 1000, 200)  == (0,    150)
    _clamp_window_size(300, 1000, 200) == (200, 400)
    _clamp_window_size(950, 1000, 200) == (850, 1000)
    """
    half_window = window_size / 2
    lh_index = 0 if (index - half_window) < 0 else index - half_window
    rh_index = data_size if (index + half_window) > data_size else index + half_window
    return (lh_index, rh_index)


def sliding_window_percentiles(data, percentiles, window_size=200):
    """Data should be a 1xn matrix.
    Returns a dictionary of:
        percentile : float -> percentile values : float list
    """
    pc_data = dict()
    for percentile in percentiles:
        pc_data[percentile] = list()
    for index, datum in enumerate(data):
        l_slice, r_slice = _clamp_window_size(index, len(data), window_size)
        window = data[l_slice:r_slice]
        assert len(window) == r_slice - l_slice
        for percentile in percentiles:
            value = calculate_percentile(percentile, datum, window)
            pc_data[percentile].append(value)
    return pc_data


def draw_subplot(axis, data, title, x_range, y_range, percentiles, window_size):
    major_xticks = compute_grid_offsets(
        x_range[0], x_range[1], GRID_MAJOR_X_DIVS)
    minor_xticks = compute_grid_offsets(
        x_range[0],x_range[1], GRID_MINOR_X_DIVS)
    major_yticks = compute_grid_offsets(
        y_range[0], y_range[1], GRID_MAJOR_Y_DIVS)
    minor_yticks = compute_grid_offsets(
        y_range[0], y_range[1], GRID_MINOR_Y_DIVS)

    style_axis(axis, major_xticks, minor_xticks, major_yticks, minor_yticks)

    # Plot original data.
    axis.plot(data, color=LINE_COLOUR, linewidth=LINE_WIDTH, label="Measurements")

    # Plot percentiles.
    pc_data = sliding_window_percentiles(data, percentiles, window_size)
    for percentile in pc_data:
        label = r"$%d^\mathsf{th}$ percentile" % int(percentile)
        axis.plot(pc_data[percentile], label=label)

    axis.set_title(title, fontsize=TITLE_FONT_SIZE)
    axis.set_xlabel("Iteration", fontsize=AXIS_FONTSIZE)
    axis.set_ylabel("Time(s)", fontsize=AXIS_FONTSIZE)
    axis.set_ylim(y_range)
    legend = axis.legend(ncol=3, fontsize='small')
    legend.draw_frame(False)
