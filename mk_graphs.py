#!/usr/bin/env python2.7
"""
Plot data from Krun results file(s).
"""

import argparse
import bz2
import datetime
import json
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
# from matplotlib.backends.backend_pdf import PdfPages
import os
import os.path
import util_graph

plt.figure(tight_layout=True)

PDF_FILENAME = 'krun_results.pdf'

SUPTITLE_FONT_SIZE = 18

# Configures border and spacing of subplots.
# Here we just make it more space efficient for the paper
SUBPLOT_PARAMS = {
    'hspace': 0.35,
    'bottom': 0.07,
    'left': 0.07,
    'right': 0.98,
    'top': 0.93,
    'wspace': 0.15,
}

EXPORT_SIZE_INCHES = 20, 8


def main(is_interactive, data_dcts, percentiles, window_size,
         level, num_samples, benchmark=None):
    """Create a new dictonary in bmark->machine->data format.
    Plot all data.
    """
    data = dict()
    if benchmark is not None:
        bmark_data = dict()
        for machine in data_dcts:
            if benchmark in data_dcts[machine]:
                bmark_data[machine] = data_dcts[machine][benchmark]
        data[benchmark] = bmark_data
        # TODO: Plot data.
    else:
        for machine in data_dcts:
            keys = sorted(data_dcts[machine]['data'].keys())
            for key in keys:
                bench, vm, variant = key.split(':')
                executions = data_dcts[machine]['data'][key]
                if len(executions) == 0:
                    print('Skipping: %s (no executions)' % key)
                elif len(executions[0]) == 0:
                    print('Skipping: %s (benchmark crashed)' % key)
                else:
                    draw_plot(is_interactive, key, executions, machine,
                              percentiles, level, num_samples, window_size)


def draw_plot(is_interactive, key, executions, machine_name,
              percentiles, level, num_samples, window_size):
    """Plot a single benchmark (may have been executed on multiple machines).
    """
    print('Plotting benchmark: %s...' % key)

    n_files = 1  # number of json files

    # find the min and max y values across all plots for this view.
    y_min, y_max = float('inf'), float('-inf')
    for execution in executions:
        y_min = min(min(execution), y_min)
        y_max = max(max(execution), y_max)

    # Allow 2% pad either side
    rng = y_max - y_min
    adj = rng * 0.02
    y_min -= adj
    y_max += adj

    fig, axes = plt.subplots(n_files, len(executions), squeeze=False)

    row, col = 0, 0
    for idx in range(len(executions)):
        data = executions[idx]
        title = '%s, Execution #%d' % (machine_name.title(), idx)
        axis = axes[row, col]
        axis.ticklabel_format(useOffset=False)
        x_bounds = [0, len(data)]
        axis.set_xlim(x_bounds)
        util_graph.draw_subplot(axis, data, title, x_bounds, [y_min, y_max],
                                percentiles, level, num_samples, window_size)
        col += 1
    row += 1
    col = 0

    key_elems = key.split(':')
    assert len(key_elems) == 3, \
            'Malformed Krun results file: bad benchmark name: %s' % key
    bench_display = util_graph.BENCHMARKS.get(
        key_elems[0], key_elems[0].title())
    display_key = '%s, %s' % (bench_display, key_elems[1])

    fig.subplots_adjust(**SUBPLOT_PARAMS)
    fig.suptitle(display_key, fontsize=SUPTITLE_FONT_SIZE, fontweight='bold')
    if is_interactive:
        mng = plt.get_current_fig_manager()
        mng.resize(*mng.window.maxsize())
        plt.show()
    else:
        filename = "graph__%s__2x1__%s__exec%03d__%s__%s.pdf" % \
                   (machine_name, key.replace(":", "_"),
                    idx, x_bounds[0], x_bounds[1])
        fig.set_size_inches(*EXPORT_SIZE_INCHES)
        plt.savefig(filename=filename, format='pdf', dpi=300)
    plt.close()


def set_pdf_metadata(pdf_document):
    """Set metadata fields inside a PDF document.
    """
    info_dict = pdf_document.info_dict()
    info_dict['Title'] = 'Krun results'
    info_dict['Author'] = 'soft-dev.org'
    info_dict['Creator'] = 'http://github.com/softdevteam/warmup_experiment'
    info_dict['Subject'] = 'Benchmarking results'
    info_dict['Keywords']= ('benchmark experiment interpreter measurement ' +
                            'software virtual machine')
    info_dict['CreationDate'] = datetime.datetime.today()
    info_dict['ModDate'] = datetime.datetime.today()


def read_krun_results_file(results_file):
    """Return the JSON data stored in a Krun results file.
    """
    results = None
    with bz2.BZ2File(results_file, 'rb') as file_:
        results = json.loads(file_.read())
        return results
    return None


def get_data_dictionaries(json_files):
    """Read a list of BZipped JSON files and return their contents as a
    dictionaries of machine name -> JSON values.
    """
    data_dictionary = dict()
    for filename in json_files:
        assert os.path.exists(filename), 'File %s does not exist.' % filename
        print('Loading: %s' % filename)
        data = read_krun_results_file(filename)
        machine_name = data['audit']['uname'].split(' ')[1]
        if '.' in machine_name:  # Remove domain, if there is one.
            machine_name = machine_name.split('.')[0]
        data_dictionary[machine_name] = data
    return data_dictionary


def create_cli_parser():
    """Create a parser to deal with command line switches.
    """
    script = os.path.basename(__file__)
    description = (('Plot data from Krun results file(s).' +
                    '\nExample usage:\n\n$ python %s -f results1.json.bz2\n' +
                    '$ python %s -i -f results1.json.bz2 -f results2.json.bz2' +
                    ' --window 250 -l 99 -s 100000 -p 99 -p 95 -p 90\n' +
                    '$ python %s -b  binarytrees:Hotspot:default-java') %
                   (script, script, script))
    parser = argparse.ArgumentParser(description)
    parser.add_argument('--interactive', '-i',
                        action='store_true',
                        dest='interactive',
                        default=False,
                        help='Display graphs (rather than writing to a file)')
    parser.add_argument('--filename', '-f',
                        action='append',
                        dest='json_files',
                        default=[],
                        type=str,
                        help=('Krun results file. This switch can be used ' +
                              'repeatedly to chart data from a number of ' +
                              'results files.'))
    parser.add_argument('--percentiles', '-p',
                        action='append',
                        dest='percentiles',
                        default=[1, 99],
                        type=int,
                        help=('Percentiles to plot. This switch can be used ' +
                              'repeatedly to chart a number of sliding ' +
                              'window percentiles.'))
    parser.add_argument('--window', '-w',
                        action='store',
                        dest='window_size',
                        default=200,
                        type=int,
                        help='Size of the sliding window used to draw percentiles.')
    parser.add_argument('--level', '-l',
                        action='store',
                        dest='level',
                        default=99.0,
                        type=float,
                        help='Level of confidence.')
    parser.add_argument('--samples', '-s',
                        action='store',
                        dest='num_samples',
                        default=10000,
                        type=int,
                        help=('Number of bootstrap samples used to estimate ' +
                              'the rolling confidence interval.'))
    parser.add_argument('--benchmark', '-b',
                        action='store',
                        dest='benchmark',
                        default=None,
                        type=str,
                        help=('Only draw charts for a specific benchmark/' +
                              'vm/variant triplet. ' +
                              'e.g. binarytrees:Hotspot:default-java'))
    return parser


if __name__ == '__main__':
    options = create_cli_parser().parse_args()
    plt.close()  # avoid extra blank window
    print (('Charting with sliding window size: %d, confidence level: %d ' +
            'bootstrap samples: %d and percentiles: %s') %
            (options.window_size, options.level, options.num_samples,
             " ".join([str(pc) for pc in options.percentiles])))
    float_percentiles = [float(pc) for pc in options.percentiles]
    main(options.interactive,
         get_data_dictionaries(options.json_files),
         float_percentiles,
         options.window_size,
         options.level,
         options.num_samples,
         benchmark=options.benchmark)
