import importlib
import logging
import os
import shutil
import time
from argparse import ArgumentParser
from pathlib import Path

import sssimp
from sssimp import config
from sssimp.utils import mkdir, path_strip, run_safely

sssimp.logger.setLevel(config.LOG_LEVEL)
sssimp.logger.addHandler(logging.StreamHandler())
sssimp.logger.handlers[0].setFormatter(logging.Formatter(config.LOG_FORMAT))


def run_generators():
    modules = set()
    for file in (sssimp.APP_DIR / "generators").glob("**/*.py"):
        module_str = path_strip(file).replace(os.path.sep, ".")[: -len(".py")]
        module = importlib.import_module(f".{module_str}", package="sssimp")
        if hasattr(module, "main"):
            modules.add(module)
        if hasattr(module, "prepare"):
            sssimp.logger.info(f"Preparing {module.__name__}")
            module.prepare()
    for module in modules:
        sssimp.logger.info(f"Running {module.__name__}")
        module.main()


def is_ignored(path: Path):
    for ignore_path in sssimp.IGNORE_ASSETS:
        if ignore_path == str(path):
            return ignore_path
        if Path(ignore_path).is_dir() and ignore_path in {
            str(x) for x in path.parents
        }:
            return ignore_path


def copy_assets():
    sssimp.logger.debug(f"Ignore list: {sssimp.IGNORE_ASSETS}")
    for file in sssimp.CONTENT_DIR.glob("**/*"):
        if not file.is_file():
            continue
        relative_path = path_strip(file, sssimp.CONTENT_DIR)
        if match := is_ignored(file):
            sssimp.logger.info(
                f"Ignoring asset {relative_path} because it matches"
                f' "{match}" from ignore list'
            )
            continue
        out_file = sssimp.OUTPUT_DIR / relative_path
        mkdir(out_file)
        sssimp.logger.info(f"Copying raw asset {file} -> {out_file}")
        shutil.copyfile(file, out_file)


parser = ArgumentParser()
parser.add_argument("output_dir", nargs="?", default="output", type=Path)
parser.add_argument("--input", dest="input_dir", default="input", type=Path)
parser.add_argument(
    "--watch",
    action="store_true",
    help="Wait for changes and rebuild as soon as one occurs",
)
parser.add_argument(
    "-V", "--version", action="version", version=sssimp.__version__
)


def run():
    if config.CLEAN_OUTPUT and sssimp.OUTPUT_DIR.exists():
        try:
            shutil.rmtree(sssimp.OUTPUT_DIR)
        except Exception:
            for f in sssimp.OUTPUT_DIR.glob("*"):
                shutil.rmtree(f)
        sssimp.logger.info(f"Deleted {sssimp.OUTPUT_DIR}")
    sssimp.logger.info("Running generators")
    run_generators()
    sssimp.logger.info("Copying raw assets")
    copy_assets()
    print()
    print(
        f"Generation finished, open {sssimp.OUTPUT_DIR.resolve().as_uri()} in browser"
    )


def get_latest_ctime():
    return max(file.stat().st_ctime for file in sssimp.INPUT_DIR.rglob("*"))


def wait_for_change():
    print("Waiting for changes...")
    current = get_latest_ctime()
    while current == get_latest_ctime():
        time.sleep(config.WATCH_WAIT_TIME)


def main():
    args = parser.parse_args()
    sssimp.OUTPUT_DIR = args.output_dir
    sssimp.INPUT_DIR = args.input_dir
    sssimp.resolve()
    if not args.watch:
        return run()

    # Only the watcher can recover from a failed build on the next change.
    while True:
        run_safely(run)
        try:
            wait_for_change()
        except KeyboardInterrupt:
            print("Stopped watcher")
            break


if __name__ == "__main__":
    main()
