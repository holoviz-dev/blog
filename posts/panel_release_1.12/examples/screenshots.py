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
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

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
                urlopen(url)
                break
            except Exception:
                time.sleep(0.2)
        yield url
    finally:
        proc.terminate()
        proc.wait()


def routing(page):
    with serve('routing.py', '--subpaths') as url:
        page.goto(f'{url}/customers')
        page.get_by_text('Umbrella').wait_for()
        page.wait_for_timeout(1000)
        page.screenshot(path=IMAGES / 'routing_list.png')
        page.get_by_text('Globex').click()
        page.wait_for_url('**/customers/globex')
        page.get_by_text('Team plan').wait_for()
        page.wait_for_timeout(500)
        page.screenshot(path=IMAGES / 'routing_detail.png')
        page.reload()
        page.get_by_text('Team plan').wait_for()
        page.go_back()
        page.get_by_text('Umbrella').wait_for()
        print('routing: reload and back work')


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
        shots = {routing: 460, tabulator: 440, chat_queue: 380, errors: 300}
        for shot, height in shots.items():
            page = browser.new_page(viewport={'width': 1000, 'height': height}, device_scale_factor=2)
            shot(page)
            page.close()
        browser.close()
