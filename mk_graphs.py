#!/usr/bin/env python2.7
"""
usage:
mk_graphs1x2.py <mode> <results file>

where mode is one of {interactive, export}
"""

import bz2
import sys
import json
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import util_graph

EXECUTIONS = 2

plt.figure(tight_layout=True)

SUPTITLE_FONT_SIZE = 18

# Configures border and spacing of subplots.
# Here we just make it more space efficient for the paper
SUBPLOT_PARAMS = {
    'hspace': 0.35,
    'bottom': 0.07,
    'left': 0.05,
    'right': 0.98,
    'top': 0.93,
    'wspace': 0.15,
}

EXPORT_SIZE_INCHES = 20, 8


def usage():
    print(__doc__)
    sys.exit(1)


def read_results_file(results_file):
    results = None
    with bz2.BZ2File(results_file, "rb") as f:
        results = json.loads(f.read())
        return results
    return None


def main(mode, data_dcts, mch_name):
    keys = sorted(data_dcts["data"].keys())
    for key in keys:
        bench, vm, variant = key.split(":")
        executions = data_dcts["data"][key]
        if len(executions) == 0:
            print "Skipping: %s (no executions)" % key
        elif len(executions[0]) == 0:
            print "Skipping: %s (benchmark crashed)" % key
        else:
            draw_plot(mode, key, executions, mch_name)


def draw_plot(mode, key, executions, mch_name):
    print("Drawing %s..." % key)

    assert len(executions) == EXECUTIONS
    n_files = 1  # number of json files

    # find the min and max y values across all plots for this view.
    y_min, y_max = float("inf"), float("-inf")
    for execution in executions:
        y_min = min(min(execution), y_min)
        y_max = max(max(execution), y_max)

    # Allow 2% pad either side
    rng = y_max - y_min
    adj = rng * 0.02
    y_min -= adj
    y_max += adj

    fig, axes = plt.subplots(n_files, EXECUTIONS, squeeze=False)

    row = 0
    col = 0

    for idx in range(EXECUTIONS):
        data = executions[idx]
        title = "%s, Execution #%d" % (mch_name.title(), idx)
        axis = axes[row, col]
        axis.ticklabel_format(useOffset=False)

        x_bounds = [0, len(data)]
        axis.set_xlim(x_bounds)
        util_graph.draw_runseq_subplot(axis, data, title, x_bounds,
                                       [y_min, y_max])
        col += 1
    row += 1
    col = 0

    key_elems = key.split(":")
    assert len(key_elems) == 3
    bench_display = util_graph.BENCHMARKS.get(
        key_elems[0], key_elems[0].title())
    display_key = "%s, %s" % (bench_display, key_elems[1])

    fig.subplots_adjust(**SUBPLOT_PARAMS)
    fig.suptitle(display_key, fontsize=SUPTITLE_FONT_SIZE, fontweight="bold")
    if mode == "interactive":
        mng = plt.get_current_fig_manager()
        mng.resize(*mng.window.maxsize())
        plt.show()
    else:
        filename = "graph__1x2__%s__%s__%s.pdf" % \
            (key.replace(":", "_"), x_bounds[0], x_bounds[1])
        fig.set_size_inches(*EXPORT_SIZE_INCHES)
        plt.savefig(filename=filename, format="pdf", dpi=300)
    plt.close()

if __name__ == "__main__":
    try:
        mode = sys.argv[1]
    except IndexError:
        usage()

    if mode not in ["interactive", "export"]:
        usage()

    try:
        json_file = sys.argv[2]
        machine_name = sys.argv[3]
    except IndexError:
        usage()

    data_dct = read_results_file(json_file)
    if data_dct is None:
        print "Could not unpack results in:", json_file
        sys.exit(1)

    plt.close()  # avoid extra blank window
    main(mode, data_dct, machine_name)
