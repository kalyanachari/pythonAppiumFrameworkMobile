import os


def take_screenshot(driver, path):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    driver.save_screenshot(path)


def timestamp():
    from datetime import datetime
    return datetime.now().strftime("%Y%m%d_%H%M%S")
