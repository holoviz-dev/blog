"""Run `python collage.py` with Panel 1.12, panel-material-ui 0.18 and Playwright Chromium."""
import asyncio
import traceback
from base64 import b64encode
from pathlib import Path

import panel as pn
import param
from playwright.sync_api import expect, sync_playwright

from app import average_order
from screenshots import IMAGES, serve


def customers():
    class Route(param.Parameterized):
        customer = param.Selector(objects=['globex', 'acme', 'initech'])

    route = Route()
    location = pn.state.location
    location.sync_path(route, '/customers/{customer}')
    accounts = route.param.customer.objects
    items = [
        {'label': name.title(), 'icon': icon, 'hint': f'/customers/{name}'}
        for name, icon in zip(accounts, ['public', 'apartment', 'terminal'])
    ]
    rail = pn.ui.NavigationRail(items=items, active=pn.bind(accounts.index, route.param.customer))
    palette = pn.ui.CommandPalette(
        items=items, placeholder='Switch customer…', show_trigger=False,
        stylesheets=['.MuiBackdrop-root { background-color: #0003 !important; }'],
    )
    palette.on_click(lambda item: location.navigate(item['hint']))
    pn.bind(lambda active: location.navigate(items[active]['hint']), rail.param.active, watch=True)

    companies = [
        {'company': 'Acme Corp', 'plan': 'Enterprise', 'seats': 120, 'status': 'Active'},
        {'company': 'Globex', 'plan': 'Team', 'seats': 18, 'status': 'Active'},
        {'company': 'Initech', 'plan': 'Team', 'seats': 25, 'status': 'Active'},
        {'company': 'Umbrella', 'plan': 'Enterprise', 'seats': 340, 'status': 'Active'},
    ]

    def selected_first(customer):
        return sorted(companies, key=lambda row: not row['company'].lower().startswith(customer))

    table = pn.ui.Table(pn.bind(selected_first, route.param.customer), columns=[
        {'key': 'company', 'label': 'Company', 'kind': 'person'},
        {'key': 'plan', 'label': 'Plan', 'kind': 'chip'},
        {'key': 'seats', 'label': 'Seats', 'kind': 'number', 'align': 'left'},
        {'key': 'status', 'label': 'Status', 'kind': 'status'},
    ], sizing_mode='stretch_width', margin=(226, 12, 0, 12))
    return pn.ui.Page(
        title='Customer portal', rail=[rail], theme='dark',
        main=[palette, table],
        theme_config={'typography': {'fontSize': 16}},
    )


def queries():
    pn.config.raw_css = ['.ace_autocomplete { font-size: 16px !important; }']
    query = 'SELECT'
    editor = pn.ui.CodeEditor(
        value=query, language='sql', cursor=(0, len(query)), code_theme='github',
        completions=['station', 'region', 'output_mw', 'online'],
        sizing_mode='stretch_width', height=114, margin=0,
        stylesheets=['.ace_editor { font-size: 19px !important; }'],
    )
    example = pn.pane.Markdown(
        '```sql\nSELECT output_mw FROM stations\nWHERE online = TRUE\n```', code_theme='github',
        sizing_mode='stretch_width', margin=(0, 10),
    )
    return pn.ui.Page(title='Queries', main=[editor, example], theme='dark')


def chat():
    async def respond(contents, user, instance):
        await asyncio.sleep(10)
        return contents

    return pn.ui.ChatInterface(
        callback=respond, when_busy='queue', dark_theme=True,
        sizing_mode='stretch_both', margin=8,
        input_params={'stylesheets': [
            '.queued-message { opacity: 1 !important; color: #ddd !important; font-size: 0.9rem !important; }',
        ]},
    )


def errors():
    try:
        average_order(total=120, orders=0)
    except ZeroDivisionError as exc:
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        return pn.ui.Traceback(
            exc, title='Average order', expanded=True, dark_theme=True, margin=10,
            traceback=f'{Path(frame.filename).name}:{frame.lineno}\nin {frame.name}()\n\n{frame.line}', variant='outlined',
            sx={
                'position': 'relative',
                '& .MuiAlert-action': {'position': 'absolute', 'right': 16},
                '& .MuiAlert-message': {'flex': 1},
                '& pre': {'whiteSpace': 'pre-wrap', 'fontSize': '0.9rem'},
                '& .traceback-summary': {'fontSize': '1rem'},
            },
        )


def capture(page, url):
    def visit(path, width, height):
        page.set_viewport_size({'width': width, 'height': height})
        page.goto(url + path, wait_until='networkidle')
        page.evaluate('document.fonts.ready')

    def screenshot():
        expect(page.locator('.pn-loading')).to_have_count(0)
        return b64encode(page.screenshot(animations='disabled')).decode()

    visit('/customers/acme', 764, 607)
    page.keyboard.press('ControlOrMeta+k')
    page.get_by_role('option', name='Globex').click()
    expect(page).to_have_url(url + '/customers/globex')
    path = page.url.removeprefix(url)
    expect(page.get_by_role('row').nth(1)).to_contain_text('Globex')
    page.keyboard.press('ControlOrMeta+k')
    expect(page.get_by_role('option', name='Acme')).to_be_visible()
    route = screenshot()

    visit('?tile=queries', 510, 306)
    page.locator('.ace_content').first.click()
    page.keyboard.press('End')
    page.keyboard.type(' out')
    expect(page.locator('.ace_autocomplete .ace_line').first).to_have_text('output_mw')
    sql = screenshot()

    visit('?tile=chat', 310, 255)
    box = page.locator('textarea').first
    for message in ['Summarize Q3 sales', 'Just the North region', 'Compare with Q2']:
        box.fill(message)
        box.press('Enter')
        expect(box).to_have_value('')
        expect(page.get_by_text(message, exact=True).first).to_be_visible()
    expect(page.locator('.queued-message')).to_have_count(2)
    queue = screenshot()

    visit('?tile=errors', 300, 250)
    expect(page.get_by_text('ZeroDivisionError').first).to_be_visible()
    expect(page.locator('pre')).to_contain_text('app.py:')
    expect(page.locator('pre')).to_contain_text('in average_order()')
    expect(page.locator('pre')).to_contain_text('return total / orders')
    return path, route, sql, queue, screenshot()


def compose(page, path, route, sql, queue, error):
    previous = IMAGES.parents[1] / 'panel_release_1.11/images/collage_1.11.png'
    logo = b64encode(previous.read_bytes()).decode()
    page.set_viewport_size({'width': 1200, 'height': 675})
    page.set_content(f'''<!doctype html>
    <style>
      body {{ height: 100vh; margin: 0 24px; color: white; font-family: system-ui, sans-serif;
        background: radial-gradient(ellipse at top left, #132947, #091522 60%, #070f19); }}
      header {{ display: flex; align-items: center; height: 104px; }}
      .logo {{ width: 118px; height: 56px; margin-top: -2px;
        background: url(data:image/png;base64,{logo}) -24px -23px / 1200px 675px; }}
      strong {{ font-size: 62px; letter-spacing: -1px; margin: -4px 0 0 12px; }}
      aside {{ margin-left: auto; text-align: right; font-size: 22px; line-height: 31px; }}
      span {{ color: #93cafa; }} i {{ color: #507aa4; font-style: normal; margin: 0 4px; }}
      main {{ display: grid; grid-template: 298px 234px / 640px 240px 240px; gap: 16px; }}
      section {{ position: relative; overflow: hidden; border-radius: 10px; background: #121212;
        box-shadow: 0 0 0 1px #ffffff12, 0 8px 20px #0006; }}
      section:first-child {{ grid-row: span 2; }} section:nth-child(2) {{ grid-column: span 2; }}
      img {{ display: block; width: 100%; }}
      label {{ position: absolute; bottom: 10px; left: 10px; border-radius: 5px;
        background: #07121ee8; padding: 3px 9px; font-size: 13px; font-weight: 500; }}
      nav {{ height: 40px; background: #273344; display: flex; align-items: center; }}
      nav::before {{ content: ''; width: 9px; height: 9px; border-radius: 50%; background: #ff625a;
        box-shadow: 15px 0 #ffbf44, 30px 0 #2acb51; margin: 0 47px 0 14px; }}
      code {{ background: #101b28; font: 15px system-ui; padding: 3px 16px; width: 78%;
        border-radius: 16px; color: #a7b9ce; }} code b {{ color: #fff; }}
    </style>
    <header><div class="logo"></div><strong>Panel 1.12</strong>
      <aside><b>URL routing <i>·</i> Free threading <i>·</i> Sticky sessions</b><br>
        <span>New Material components <i>·</i> Queued chat <i>·</i> Code completion</span></aside>
    </header>
    <main>
      <section><nav><code>localhost:5006<b>{path}</b></code></nav>
        <img src="data:image/png;base64,{route}"><label>URL routing</label></section>
      <section><img src="data:image/png;base64,{sql}"><label>Code completion</label></section>
      <section><img src="data:image/png;base64,{queue}"><label>Queued chat</label></section>
      <section><img src="data:image/png;base64,{error}"><label>Traceback</label></section>
    </main>''')
    page.screenshot(path=IMAGES / 'collage_1.12.png')


if __name__ == '__main__':
    with serve('collage.py', '--subpaths') as url, sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(device_scale_factor=2, color_scheme='dark')
        compose(page, *capture(page, url))
        browser.close()
elif pn.state.served:
    pn.extension('codeeditor', theme='dark', throttled=True)
    apps = {'customers': customers, 'queries': queries, 'chat': chat, 'errors': errors}
    tile = pn.state.session_args.get('tile', [b'customers'])[0].decode()
    apps[tile]().servable()
