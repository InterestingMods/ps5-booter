"""Optional regression test. Run with Python, Playwright and Chrome installed."""
import sys
import tempfile
import threading
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app_picker
import macros
import setup_ui


def editor(browser, url, width):
    page = browser.new_page(viewport={'width': width, 'height': 820})
    page.route('**/runtime', lambda route: route.fulfill(json={'homeAssistant': True}))
    page.goto(url)
    page.wait_for_selector('#ready')
    page.click('#macroTab')
    page.wait_for_selector('#sequence li')
    return page


def values(page):
    return page.locator('#sequence li').nth(5).locator('input')


def check(page):
    expect(values(page).last).to_have_value('8')
    expect(values(page).first).to_have_value('4')
    expect(page.locator('#macroDelay')).to_have_value('17')


def pairing_check(browser, url):
    page = browser.new_page(viewport={'width':390,'height':820})
    keyboard = dict(available=True, powered=False, consoles=[], problem='Turn on Bluetooth.')
    page.route('**/keyboard', lambda route: route.fulfill(json=keyboard))
    events = iter([dict(phase='timeout', message='No pairing request reached Booter.'),
                   dict(phase='code', seconds=21, token='test'),
                   dict(phase='paired', address='02:00:00:00:00:01')])
    page.route('**/pair', lambda route: route.fulfill(json=next(events)))
    page.goto(url)
    page.click('#editSetup')
    page.click('#steps button:last-child')
    expect(page.locator('#checkResult')).to_contain_text('Turn on Bluetooth')
    expect(page.locator('#startPair')).to_be_disabled()
    keyboard.update(powered=True, problem='')
    page.click('#recheck')
    expect(page.locator('#checkResult')).to_contain_text('hci0')
    page.click('#startPair')
    expect(page.locator('#startPair')).to_have_text('Try pairing again')
    page.click('#startPair')
    expect(page.locator('#pairStatus')).to_contain_text('21 seconds')
    page.fill('#pin', '012345')
    page.click('#sendPin')
    expect(page.locator('#pairStatus')).to_contain_text('Keyboard paired')
    expect(page.locator('#pin')).to_have_value('')
    page.close()


def run(browser, url):
    pairing_check(browser, url)
    desktop = editor(browser, url, 1040)
    mobile = editor(browser, url, 390)
    desktop.click('#setupTab')
    values(mobile).last.fill('8')
    values(mobile).first.fill('4')
    mobile.fill('#macroDelay', '17')
    mobile.click('#saveMacro')
    expect(mobile.locator('#macroFeedback')).to_contain_text('Saved on your server.')
    assert macros.read()[5] == dict(key='right', count=8, wait=4)
    assert setup_ui.read()['delay'] == 17
    check(mobile)
    desktop.click('#macroTab')
    check(desktop)
    values(desktop).first.fill('7')
    desktop.click('#setupTab')
    desktop.click('#macroTab')
    expect(values(desktop).first).to_have_value('7')
    desktop.click('#resetMacro')
    check(desktop)
    mobile.reload()
    mobile.click('#macroTab')
    check(mobile)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as root, sync_playwright() as pw, \
            patch.object(setup_ui, 'power', return_value='on'), \
            patch.object(macros, 'supported', return_value=True), \
            HTTPServer(('127.0.0.1', 0), app_picker.Picker) as server:
        setup_ui.DATA = Path(root)
        setup_ui.CONFIG = Path(root) / 'setup.json'
        setup_ui.save(dict(ip='192.168.1.5', console='02:00:00:00:00:01',
                           controller='02:00:00:00:00:02', delay=20))
        macros.save(macros.PRESET)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel='chrome', headless=True)
        try:
            run(browser, f'http://127.0.0.1:{server.server_port}')
        finally:
            browser.close()
            server.shutdown()
