"""Run `python scaling_chart.py` with HoloViews, Bokeh and Playwright (Chromium)."""

from pathlib import Path

import holoviews as hv
from bokeh.embed import file_html
from bokeh.layouts import row
from bokeh.models import NumeralTickFormatter, Title
from bokeh.resources import INLINE
from playwright.sync_api import sync_playwright

hv.extension('bokeh')

# T14, 512 sessions: median replies/s for 1 ms and 50 ms callbacks, respectively.
# BASELINE-2026-12.md, Panel 1.11.2, Python 3.14 (all replies, not original-only).
default = (470.0, 20.1)
non_sticky = (4561.3, 185.5)

# LOOPS-2026-12.md, Panel 1.12 (3bf3a3040), in order of worker count.
workers = [4, 8, 16]
sticky = ([1878.0, 3265.7, 4592.3], [75.7, 145.0, 182.7])  # 3.14 p4, p8, p16
one_loop = ([1796.8, 1708.6, 1790.2], [69.1, 140.1, 165.1])  # 3.14t t4, t8, t16
eight_loops = ([2159.2, 3331.7, 4047.7], [70.7, 139.1, 166.2])  # 3.14t l8+t4, l8+t8, l8+t16


def chart(i, background, ink, muted, blue, orange):
    layers = []
    for rates, color, marker, size, dash in [
        (sticky, ink, 'square', 8, 'solid'),
        (eight_loops, blue, 'circle', 11, 'solid'),
        (one_loop, orange, 'circle', 6, 'dashed'),
    ]:
        data = (workers, rates[i])
        layers.append(hv.Curve(data).opts(color=color, line_width=3, line_dash=dash))
        layers.append(hv.Scatter(data).opts(color=color, marker=marker, size=size))

    # 1.11.2 was only measured at one and 16 processes. Leave the gap open.
    layers.append(hv.Scatter([(1, default[i]), (16, non_sticky[i])]).opts(
        line_color=muted, line_width=2, fill_alpha=0, size=16,
    ))
    layers.append(hv.Text(2, default[i], '1.11.2 default').opts(text_color=muted))

    # Separate near-coincident endpoints without moving the measurements.
    for value, label, color, label_y in [
        (non_sticky[i], '1.11.2 non-sticky', muted, (5100, 207)),
        (sticky[i][-1], '1.12 sticky', ink, (4630, 188)),
        (eight_loops[i][-1], '8 loops (3.14t)', blue, (4048, 166)),
        (one_loop[i][-1], '1 loop (3.14t)', orange, (1790, 146)),
    ]:
        layers.append(hv.Segments([(16.6, value, 18, label_y[i])]).opts(color=color, line_width=1.5))
        layers.append(hv.Text(18.3, label_y[i], label).opts(text_color=color, text_font_style='bold'))

    plot = hv.Overlay(layers).opts(
        hv.opts.Text(text_align='left', text_font_size='15px'),
        hv.opts.Overlay(
            width=450, height=355, title=('1 ms callbacks', '50 ms callbacks')[i],
            xlabel='', ylabel='Replies per second',
            xlim=(0, 28), xticks=[1, *workers], ylim=(0, (5400, 220)[i]),
            yticks=list(range(0, 5001, 1000)) if i == 0 else [0, 50, 100, 150, 200],
            yformatter=NumeralTickFormatter(format='0,0'),
            toolbar=None, show_grid=False, show_frame=False, show_legend=False,
        ),
    )
    fig = hv.render(plot)
    fig.background_fill_color = fig.border_fill_color = background
    fig.title.update(text_color=ink, text_font_size='20px', align='left')
    for axis in fig.axis:
        axis.update(
            major_label_text_color=ink, major_label_text_font_size='14px',
            axis_label_text_color=ink, axis_label_text_font_size='15px',
            axis_label_text_font_style='normal', axis_line_color=muted,
            major_tick_line_color=muted, minor_tick_line_color=None,
        )
    fig.xaxis.bounds = (0, 16.5)
    # Center the title under the ticks, excluding the space for the series labels.
    fig.add_layout(Title(
        text='Processes or threads', offset=40, text_color=ink,
        text_font_size='15px', text_font_style='normal',
    ), 'below')
    return fig


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for name, palette in [
            ('scaling', ('#ffffff', '#303c4d', '#677383', '#006ca5', '#b84700')),
            ('scaling-dark', ('#20242b', '#e3e7ed', '#a8b3c1', '#56b4e9', '#ffab53')),
        ]:
            panels = row(chart(0, *palette), chart(1, *palette))
            page = browser.new_page(device_scale_factor=2)
            page.set_content(file_html(panels, INLINE))
            page.add_style_tag(content=f'body {{ background: {palette[0]}; }}')
            page.wait_for_function('Bokeh.documents[0].is_idle')
            page.locator('.bk-Row').screenshot(path=Path(__file__).parent / 'images' / f'{name}.png')
        browser.close()
