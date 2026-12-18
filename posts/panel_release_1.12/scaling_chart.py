"""Run `python scaling_chart.py` with HoloViews, Bokeh and Playwright (Chromium)."""

from pathlib import Path

import holoviews as hv
from bokeh.embed import file_html
from bokeh.layouts import row
from bokeh.models import Label, NumeralTickFormatter, Title
from bokeh.plotting import figure
from bokeh.resources import INLINE
from playwright.sync_api import sync_playwright

hv.extension('bokeh')

# T14, 512 sessions: median replies/s for 1 ms and 50 ms callbacks, respectively.
# LOOPS-2026-12.md, Panel 1.12 (3bf3a3040), in order of worker count.
workers = [4, 8, 16]
sticky = ([1878.0, 3265.7, 4592.3], [75.7, 145.0, 182.7])  # 3.14 p4, p8, p16
one_loop = ([1796.8, 1708.6, 1790.2], [69.1, 140.1, 165.1])  # 3.14t t4, t8, t16
eight_loops = ([2159.2, 3331.7, 4047.7], [70.7, 139.1, 166.2])  # 3.14t l8+t4, l8+t8, l8+t16


# CHURN-2026-12.md, sales dashboard: p95 wait in seconds for the first filter
# reply during a 512-session burst and at two opens and two closes per second.
startup = [
    ('Shared socket', 61.46, 7.31),
    ('Sticky routing', 18.43, 6.78),
    ('1 loop + 16 threads', 120.06, 25.81),
    ('4 loops + 8 threads', 105.75, 3.30),
    ('8 loops + 16 threads', 105.18, 13.26),
]


def chart(i, background, ink, muted, blue, orange):
    layers = []
    for rates, color, marker, size, fill, dash in [
        (sticky, blue, 'square', 8, blue, 'solid'),
        (eight_loops, orange, 'circle', 11, orange, 'solid'),
        (one_loop, orange, 'circle', 6, background, 'dashed'),
    ]:
        data = (workers, rates[i])
        layers.append(hv.Curve(data).opts(color=color, line_width=3, line_dash=dash))
        layers.append(hv.Scatter(data).opts(color=color, marker=marker, size=size, fill_color=fill))

    # Separate near-coincident endpoints without moving the measurements.
    for value, label, color, label_y in [
        (sticky[i][-1], 'Sticky processes', blue, (4630, 188)),
        (eight_loops[i][-1], '8 loops + threads', orange, (4048, 166)),
        (one_loop[i][-1], '1 loop + threads', orange, (1790, 146)),
    ]:
        layers.append(hv.Segments([(16.6, value, 18, label_y[i])]).opts(color=color, line_width=1.5))
        layers.append(hv.Text(18.3, label_y[i], f'{label}: {value:,.0f}').opts(text_color=color, text_font_style='bold'))

    plot = hv.Overlay(layers).opts(
        hv.opts.Text(text_align='left', text_font_size='15px'),
        hv.opts.Overlay(
            width=450, height=355, title=('1 ms callbacks', '50 ms callbacks')[i],
            xlabel='Processes (sticky) or callback threads (free-threaded)',
            ylabel='Replies per second',
            xlim=(3, 32), xticks=workers, ylim=(0, (5200, 210)[i]),
            yticks=list(range(0, 5001, 1000)) if i == 0 else [0, 50, 100, 150, 200],
            yformatter=NumeralTickFormatter(format='0,0'),
            toolbar=None, show_grid=False, show_frame=False, show_legend=False,
        ),
    )
    fig = hv.render(plot)
    style(fig, background, ink, muted)
    fig.xaxis.bounds = (4, 16)
    return fig


def style(fig, background, ink, muted):
    fig.background_fill_color = fig.border_fill_color = background
    fig.title.update(text_color=ink, text_font_size='20px', align='left')
    for axis in fig.axis:
        axis.update(
            major_label_text_color=ink, major_label_text_font_size='14px',
            axis_label_text_color=ink, axis_label_text_font_size='15px',
            axis_label_text_font_style='normal', axis_line_color=muted,
            major_tick_line_color=muted, minor_tick_line_color=None,
        )


def startup_chart(i, background, ink, muted, blue, orange):
    ticks = [0, 30, 60, 90, 120] if i == 0 else [0, 5, 10, 15, 20, 25]
    fig = figure(
        title=('512 visitors at once', '2 new visitors per second')[i],
        x_range=(0, (145, 31)[i]), x_axis_label='Wait in seconds (95th percentile)',
        y_range=(6.6, -0.5), frame_width=365, height=305,
        toolbar_location=None, outline_line_color=None,
    )
    style(fig, background, ink, muted)
    fig.add_layout(Title(
        text=('(no other visitors active)', '(while 256 others are active)')[i],
        text_color=ink, text_font_size='15px', text_font_style='normal',
    ), 'above')
    fig.xaxis.ticker = ticks
    fig.xaxis.bounds = (0, ticks[-1])
    fig.grid.visible = False
    fig.yaxis.visible = i == 0
    rows = [1, 2, 4, 5, 6]
    fig.yaxis.ticker = rows
    fig.yaxis.major_label_overrides = {y: data[0] for y, data in zip(rows, startup)}
    fig.yaxis.update(axis_line_color=None, major_tick_line_color=None, major_label_text_font_size='15px')
    if i == 0:
        for y, label, color in [(0, '16 processes (Python 3.14)', blue), (3, 'Free-threaded Python 3.14t', orange)]:
            fig.add_layout(Label(
                x=0, y=y, text=label, text_baseline='middle',
                text_color=color, text_font_size='15px', text_font_style='bold',
            ))

    waits = [data[i + 1] for data in startup]
    fig.hbar(y=rows, right=waits, height=0.62, fill_color=[blue, blue, orange, orange, orange], line_color=None)
    fig.text(
        waits, rows, [f'{v:.0f} s' for v in waits], x_offset=6, text_baseline='middle',
        text_color=ink, text_font_size='15px', text_font_style='bold',
    )
    return fig


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for suffix, palette in [
            ('', ('#ffffff', '#303c4d', '#677383', '#006ca5', '#b84700')),
            ('-dark', ('#20242b', '#e3e7ed', '#a8b3c1', '#56b4e9', '#ffab53')),
        ]:
            for name, plot in [('scaling', chart), ('startup', startup_chart)]:
                panels = row(plot(0, *palette), plot(1, *palette))
                page = browser.new_page(device_scale_factor=2)
                page.set_content(file_html(panels, INLINE))
                page.add_style_tag(content=f'body {{ background: {palette[0]}; }}')
                page.wait_for_function('Bokeh.documents[0].is_idle')
                path = Path(__file__).parent / 'images' / f'{name}{suffix}.png'
                page.locator('.bk-Row').screenshot(path=path)
                page.close()
        browser.close()
