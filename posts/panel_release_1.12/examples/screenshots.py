"""Render the screenshots in ../images from the example apps.

Run with Panel 1.12 and panel-material-ui 0.18 installed:

    python screenshots.py
"""
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).parent
IMAGES = HERE.parent / 'images'


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


@contextmanager
def serve(app, *args):
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, '-m', 'panel', 'serve', str(HERE / app), '--address', '127.0.0.1',
         '--port', str(port), '--allow-websocket-origin', f'127.0.0.1:{port}', *args],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f'http://127.0.0.1:{port}/{Path(app).stem}'
    try:
        for _ in range(100):
            try:
                with urlopen(url):
                    break
            except URLError:
                time.sleep(0.2)
        else:
            raise TimeoutError(f'{app} did not start at {url}')
        yield url
    finally:
        proc.terminate()
        proc.wait()


def routing(page):
    with serve('routing.py', '--subpaths') as url:
        page.goto(f'{url}/customers')
        customers = page.get_by_role('button', name='Customers')
        globex = page.get_by_role('button', name='Globex')

        def check_page(title, path):
            expect(page.get_by_role('heading', name=title)).to_be_visible()
            expect(page).to_have_url(f'{url}/{path}')

        check_page('Customers', 'customers')
        customers.focus()
        page.keyboard.press('Tab')
        expect(globex).to_be_focused()
        page.keyboard.press('Enter')
        check_page('Globex', 'customers/globex')
        page.reload()
        check_page('Globex', 'customers/globex')
        page.get_by_role('button', name='Settings').click()
        check_page('Settings', 'settings')
        page.go_back()
        check_page('Globex', 'customers/globex')
        page.go_forward()
        check_page('Settings', 'settings')
        page.go_back()
        check_page('Globex', 'customers/globex')
        customers.click()
        check_page('Customers', 'customers')


def components(page):
    with serve('components.py') as url:
        page.goto(url)
        expect(page.get_by_text('Umbrella')).to_be_visible()
        page.evaluate('document.fonts.ready')
        page.screenshot(path=IMAGES / 'customers.png', animations='disabled')
        page.keyboard.press('ControlOrMeta+k')
        expect(page.get_by_role('option', name='Team')).to_be_visible()
        page.screenshot(path=IMAGES / 'command_palette.png', animations='disabled')
        page.get_by_role('combobox').fill('ent')
        expect(page.get_by_role('option')).to_have_count(1)
        page.keyboard.press('Enter')
        expect(page.get_by_text('Globex')).not_to_be_visible()
        expect(page.get_by_text('Umbrella')).to_be_visible()


def tabulator(page):
    with serve('tabulator.py') as url:
        page.goto(url)
        page.locator('.tabulator-row').first.wait_for()
        page.locator('.tabulator-row:visible').nth(1).locator('.tabulator-cell:visible').first.click()
        page.wait_for_timeout(1000)
        page.screenshot(path=IMAGES / 'tabulator_material.png')


def chat_queue(page):
    with serve('chat_queue.py') as url:
        page.goto(url)
        box = page.locator('textarea').first
        box.wait_for()
        for text in ['Summarize the Q3 numbers', 'Only for the North region', 'And compare with Q2']:
            box.fill(text)
            box.press('Enter')
            page.wait_for_timeout(300)
        page.wait_for_timeout(700)
        page.screenshot(path=IMAGES / 'chat_queue.png')


def errors(page):
    with serve('errors.py') as url:
        page.goto(url)
        box = page.locator('textarea').first
        box.wait_for()
        box.fill('What is the average order size?')
        box.press('Enter')
        page.get_by_text('ZeroDivisionError').first.wait_for()
        page.wait_for_timeout(1000)
        page.screenshot(path=IMAGES / 'traceback.png')


if __name__ == '__main__':
    IMAGES.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        shots = {routing: 300, components: 460, tabulator: 440, chat_queue: 380, errors: 300}
        for shot, height in shots.items():
            page = browser.new_page(viewport={'width': 1000, 'height': height}, device_scale_factor=2)
            shot(page)
            page.close()
        browser.close()
